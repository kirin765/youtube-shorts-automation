"""
Script Generator - Generate 30-60 second scripts for Shorts
"""
import json
import requests
from .logger import PipelineLogger

class ScriptGenerator:
    """Generate video scripts for YouTube Shorts"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.openai_config = config.get('openai', {})
        self.pipeline_config = config.get('pipeline', {})
        
    def generate_script(self, topic: dict, max_duration: int = None) -> str:
        """Generate script for a topic"""
        
        if max_duration is None:
            max_duration = self.pipeline_config.get('max_duration', 60)
            
        target_words = max_duration * 2  # ~2 words per second for natural speech
        
        self.logger.info(f"Generating script for: {topic.get('topic', 'Unknown')}")
        
        prompt = f"""Generate a YouTube Shorts script (30-{max_duration} seconds spoken length).

Topic: {topic.get('topic')}
Hook: {topic.get('hook')}
Category: {topic.get('category')}

Requirements:
- Total spoken duration: {max_duration} seconds maximum
- Target word count: {target_words} words maximum
- Include the hook at the start
- Engaging, fast-paced content
- No filler words
- Natural conversational tone
- Include 1-2 call-to-actions at the end

Return ONLY the script text, nothing else."""

        script = self._call_llm(prompt, target_words)
        
        self.logger.info(f"Generated script: {len(script.split())} words")
        
        return script
    
    def _call_llm(self, prompt: str, max_tokens: int) -> str:
        """Call LLM API"""
        
        api_key = self.openai_config.get('api_key')
        base_url = self.openai_config.get('base_url', 'https://api.openai.com/v1')
        model = self.openai_config.get('model', 'gpt-4')
        
        if not api_key:
            self.logger.warning("No OpenAI API key - using fallback script")
            return self._fallback_script()
        
        try:
            response = requests.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "You are a YouTube Shorts script writer. Write engaging, viral-worthy scripts."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": self.openai_config.get('temperature', 0.8),
                    "max_tokens": max_tokens * 3  # Extra buffer
                },
                timeout=30
            )
            
            response.raise_for_status()
            
            script = response.json()['choices'][0]['message']['content'].strip()
            
            return script
            
        except Exception as e:
            self.logger.error(f"LLM API error: {str(e)}", exc_info=True)
            return self._fallback_script()
    
    def _fallback_script(self) -> str:
        """Fallback script when LLM is unavailable"""
        
        return """Wait, did you know this about AI?

In 2025, AI changed everything. From healthcare to entertainment, AI is everywhere.

And the best part? It's only getting started.

What do you think? Let me know in the comments!

#AI #Tech #Innovation #2025"""
    
    def estimate_duration(self, script: str) -> float:
        """Estimate script duration in seconds"""
        
        words = len(script.split())
        # Average speaking rate: 150 words per minute = 2.5 words per second
        return words / 2.5
