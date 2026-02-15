"""
Video Assembler - Combine video clips with audio using FFmpeg
"""
import os
import subprocess
import json
from pathlib import Path
from typing import Optional
from .logger import PipelineLogger

class VideoAssembler:
    """Assemble video with audio using FFmpeg"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.pipeline_config = config.get('pipeline', {})
        self.folders = config.get('folders', {})
        
    def assemble(self, video_path: str, audio_path: str, 
                 output_filename: str = None, add_subtitles: bool = False,
                 script: str = None) -> Optional[str]:
        """Assemble final video with audio"""
        
        if not os.path.exists(video_path):
            self.logger.error(f"Video file not found: {video_path}")
            return None
            
        if not os.path.exists(audio_path):
            self.logger.error(f"Audio file not found: {audio_path}")
            return None
        
        output_folder = self.folders.get('output', '/project/output')
        temp_folder = self.folders.get('temp', '/project/temp')
        
        os.makedirs(output_folder, exist_ok=True)
        os.makedirs(temp_folder, exist_ok=True)
        
        if output_filename is None:
            output_filename = f"shorts_{int(os.times().elapsed * 1000)}.mp4"
        
        output_path = os.path.join(output_folder, output_filename)
        
        # Get audio duration
        audio_duration = self._get_duration(audio_path)
        
        self.logger.info(f"Assembling video (audio duration: {audio_duration:.2f}s)")
        
        # Step 1: Trim video to match audio duration
        temp_video = os.path.join(temp_folder, f"trimmed_{os.path.basename(video_path)}")
        
        trim_result = self._trim_video(video_path, temp_video, audio_duration)
        
        if not trim_result:
            self.logger.error("Failed to trim video")
            return None
        
        # Step 2: Add subtitles if requested
        final_video = temp_video
        
        if add_subtitles and script:
            subtitled_video = os.path.join(temp_folder, f"subtitled_{output_filename}")
            
            sub_result = self._add_subtitles(temp_video, subtitled_video, script)
            
            if sub_result:
                final_video = subtitled_video
                os.remove(temp_video)
        
        # Step 3: Combine with audio
        combine_result = self._combine_audio_video(final_video, audio_path, output_path)
        
        # Cleanup temp files
        try:
            if final_video != output_path and os.path.exists(final_video):
                os.remove(final_video)
            if temp_video != final_video and os.path.exists(temp_video):
                os.remove(temp_video)
        except:
            pass
        
        if combine_result:
            self.logger.info(f"Video assembled: {output_path}")
            return output_path
        else:
            self.logger.error("Failed to combine video and audio")
            return None
    
    def _trim_video(self, input_path: str, output_path: str, duration: float) -> bool:
        """Trim video to specified duration"""
        
        try:
            cmd = [
                'ffmpeg', '-y',
                '-i', input_path,
                '-t', str(duration),
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', '23',
                '-c:a', 'aac',
                '-b:a', '128k',
                output_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                return True
            else:
                self.logger.error(f"FFmpeg trim error: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Video trim failed: {str(e)}")
            return False
    
    def _add_subtitles(self, video_path: str, output_path: str, script: str) -> bool:
        """Add burned-in subtitles to video"""
        
        # Create subtitle file
        subtitles = self._create_srt(script)
        
        temp_folder = self.folders.get('temp', '/project/temp')
        subtitle_path = os.path.join(temp_folder, "subtitles.srt")
        
        with open(subtitle_path, 'w', encoding='utf-8') as f:
            f.write(subtitles)
        
        try:
            cmd = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-vf', f"subtitles='{subtitle_path}':force_style='FontSize=24,PrimaryColour=&Hffffff,OutlineColour=&H80000000,BorderStyle=3'",
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', '23',
                '-c:a', 'copy',
                output_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180
            )
            
            # Cleanup subtitle file
            if os.path.exists(subtitle_path):
                os.remove(subtitle_path)
            
            if result.returncode == 0:
                return True
            else:
                self.logger.error(f"Subtitle error: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Subtitle addition failed: {str(e)}")
            return False
    
    def _create_srt(self, text: str) -> str:
        """Create SRT subtitle file from text"""
        
        # Split text into reasonable chunks
        words = text.split()
        chunks = []
        current_chunk = []
        current_length = 0
        
        max_chars = 50  # Max chars per line
        
        for word in words:
            if current_length + len(word) + 1 <= max_chars:
                current_chunk.append(word)
                current_length += len(word) + 1
            else:
                if current_chunk:
                    chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_length = len(word)
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        # Estimate duration per chunk
        total_words = len(words)
        num_chunks = len(chunks)
        
        if num_chunks > 0:
            duration_per_chunk = (total_words / 2.5) / num_chunks  # words per second / chunks
        else:
            duration_per_chunk = 3
        
        # Generate SRT
        srt_content = ""
        start_time = 0
        
        for i, chunk in enumerate(chunks):
            start = self._format_srt_time(start_time)
            end = self._format_srt_time(start_time + duration_per_chunk)
            
            srt_content += f"{i + 1}\n"
            srt_content += f"{start} --> {end}\n"
            srt_content += f"{chunk}\n\n"
            
            start_time += duration_per_chunk
        
        return srt_content
    
    def _format_srt_time(self, seconds: float) -> str:
        """Format time for SRT"""
        
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    def _combine_audio_video(self, video_path: str, audio_path: str, output_path: str) -> bool:
        """Combine video with audio"""
        
        try:
            cmd = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-i', audio_path,
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', '23',
                '-c:a', 'aac',
                '-b:a', '128k',
                '-shortest',
                output_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180
            )
            
            if result.returncode == 0:
                return True
            else:
                self.logger.error(f"FFmpeg combine error: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Video combine failed: {str(e)}")
            return False
    
    def _get_duration(self, file_path: str) -> float:
        """Get media duration using ffprobe"""
        
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", file_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            return float(result.stdout.strip())
            
        except Exception:
            return 60  # Default fallback
    
    def create_loop_video(self, video_path: str, target_duration: float,
                          output_filename: str = None) -> Optional[str]:
        """Create looping video for longer audio"""
        
        output_folder = self.folders.get('output', '/project/output')
        
        if output_filename is None:
            output_filename = f"looped_{os.path.basename(video_path)}"
        
        output_path = os.path.join(output_folder, output_filename)
        
        try:
            # Use loop filter to extend video
            cmd = [
                'ffmpeg', '-y',
                '-stream_loop', '-1',
                '-i', video_path,
                '-t', str(target_duration),
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', '23',
                output_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180
            )
            
            if result.returncode == 0:
                return output_path
            else:
                self.logger.error(f"Loop video error: {result.stderr}")
                return None
                
        except Exception as e:
            self.logger.error(f"Loop video failed: {str(e)}")
            return None
