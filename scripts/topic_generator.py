"""
Topic Generator - Generate Shorts topic ideas using LLM
"""
import json
import random
from typing import List, Dict
import requests
from .logger import PipelineLogger

class TopicGenerator:
    """Generate Shorts topic ideas"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.openai_config = config.get('openai', {})
        self.topics_config = config.get('topics', {})
        
    def generate_topics(self, category: str = None, count: int = None) -> List[Dict]:
        """Generate topic ideas using LLM"""
        
        if count is None:
            count = self.topics_config.get('number_of_ideas', 5)
            
        categories = self.topics_config.get('categories', ['tech', 'lifestyle', 'education'])
        
        if category is None:
            category = random.choice(categories)
            
        self.logger.info(f"Generating {count} topics for category: {category}")
        
        prompt = f"""Generate {count} YouTube Shorts topic ideas about {category}.
        
Each topic should be:
- Viral and engaging
- 30-60 second content
- Trending format
- Controversial or surprising

Return as JSON array with fields:
- topic: Main topic title
- hook: Attention-grabbing opening line
- category: {category}
- hashtags: Array of 3-5 hashtags

Example format:
[
  {{"topic": "...", "hook": "...", "category": "...", "hashtags": ["#tag1", "#tag2"]}}
]"""

        topics = self._call_llm(prompt)
        
        self.logger.info(f"Generated {len(topics)} topics")
        
        return topics
    
    def _call_llm(self, prompt: str) -> List[Dict]:
        """Call LLM API"""
        
        api_key = self.openai_config.get('api_key')
        base_url = self.openai_config.get('base_url', 'https://api.openai.com/v1')
        model = self.openai_config.get('model', 'gpt-4')
        
        if not api_key:
            self.logger.warning("No OpenAI API key - using fallback topics")
            return self._fallback_topics()
        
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
                        {"role": "system", "content": "You are a YouTube Shorts expert who generates viral content ideas."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": self.openai_config.get('temperature', 0.8),
                    "max_tokens": self.openai_config.get('max_tokens', 1000)
                },
                timeout=30
            )
            
            response.raise_for_status()
            
            content = response.json()['choices'][0]['message']['content']
            
            # Extract JSON from response
            json_start = content.find('[')
            json_end = content.rfind(']') + 1
            
            if json_start >= 0 and json_end > json_start:
                topics = json.loads(content[json_start:json_end])
                return topics
            else:
                # Try to parse whole response as JSON
                topics = json.loads(content)
                return topics
                
        except Exception as e:
            self.logger.error(f"LLM API error: {str(e)}", exc_info=True)
            return self._fallback_topics()
    
    def _fallback_topics(self) -> List[Dict]:
        """Fallback topics when LLM is unavailable"""
        
        return [
            {
                "topic": "AI Changed Everything in 2025",
                "hook": "You won't believe what AI did this year!",
                "category": "tech",
                "hashtags": ["#AI", "#Tech", "#Innovation", "#2025"]
            },
            {
                "topic": "Stop Making This Mistake",
                "hook": "90% of people are doing this wrong!",
                "category": "education",
                "hashtags": ["#Education", "#Tips", "#LifeHacks"]
            },
            {
                "topic": "Morning Routine That Changed My Life",
                "hook": "This completely transformed my productivity!",
                "category": "lifestyle",
                "hashtags": ["#MorningRoutine", "#Productivity", "#SelfImprovement"]
            }
        ]
    
    def select_topic(self, topics: List[Dict]) -> Dict:
        """Select best topic from generated list"""
        
        # Simple selection - could be enhanced with analytics
        return random.choice(topics)
