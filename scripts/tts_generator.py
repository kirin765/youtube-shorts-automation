"""
TTS Generator - Generate audio using ElevenLabs API
"""
import os
import requests
from pathlib import Path
from .logger import PipelineLogger

class TTSGenerator:
    """Generate text-to-speech audio using ElevenLabs"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.elevenlabs_config = config.get('elevenlabs', {})
        self.pipeline_config = config.get('pipeline', {})
        self.folders = config.get('folders', {})
        
    def generate(self, script: str, output_filename: str = None) -> str:
        """Generate TTS audio from script"""
        
        api_key = self.elevenlabs_config.get('api_key')
        voice_id = self.elevenlabs_config.get('voice_id', 'EXAVITQu4vr4xnSDxMaL')
        
        if not api_key:
            self.logger.error("No ElevenLabs API key configured")
            return None
        
        audio_folder = self.folders.get('audio', '/project/audio')
        os.makedirs(audio_folder, exist_ok=True)
        
        if output_filename is None:
            output_filename = f"tts_{int(os.times().elapsed * 1000)}.mp3"
        
        output_path = os.path.join(audio_folder, output_filename)
        
        self.logger.info(f"Generating TTS audio: {output_path}")
        
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": api_key
            }
            
            data = {
                "text": script,
                "model_id": self.elevenlabs_config.get('model', 'eleven_monolingual_v1'),
                "voice_settings": {
                    "stability": self.elevenlabs_config.get('stability', 0.5),
                    "similarity_boost": self.elevenlabs_config.get('similarity_boost', 0.75)
                }
            }
            
            response = requests.post(url, json=data, headers=headers, timeout=120)
            
            response.raise_for_status()
            
            # Save audio file
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            self.logger.info(f"TTS generated: {output_path}")
            
            return output_path
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"TTS generation failed: {str(e)}", exc_info=True)
            return None
    
    def get_duration(self, audio_path: str) -> float:
        """Get audio duration in seconds using ffprobe"""
        
        import subprocess
        
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", audio_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            duration = float(result.stdout.strip())
            self.logger.info(f"Audio duration: {duration:.2f}s")
            
            return duration
            
        except Exception as e:
            self.logger.error(f"Failed to get audio duration: {str(e)}")
            return 0
    
    def adjust_for_duration(self, script: str, target_duration: float) -> str:
        """Adjust script to match target duration"""
        
        current_duration = self.estimate_duration(script)
        ratio = target_duration / current_duration
        
        if ratio < 0.8:
            # Script too long - shorten
            words = script.split()
            new_word_count = int(len(words) * ratio)
            script = ' '.join(words[:new_word_count])
            self.logger.info(f"Shortened script from {current_duration:.1f}s to {self.estimate_duration(script):.1f}s")
            
        elif ratio > 1.2:
            # Script too short - could expand (not implemented)
            self.logger.warning(f"Script may be too short: {current_duration:.1f}s vs target {target_duration}s")
        
        return script
    
    def estimate_duration(self, text: str) -> float:
        """Estimate speech duration in seconds"""
        
        words = len(text.split())
        # Average speaking rate
        return words / 2.5
