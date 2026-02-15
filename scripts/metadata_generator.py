"""
Metadata Generator - Generate YouTube title, description, and hashtags
"""
import json
import requests
from typing import Dict, List
from .logger import PipelineLogger

class MetadataGenerator:
    """Generate YouTube video metadata"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.openai_config = config.get('openai', {})
        
    def generate(self, topic: dict, script: str = None) -> Dict:
        """Generate complete metadata for YouTube"""
        
        title = self.generate_title(topic)
        description = self.generate_description(topic, script)
        hashtags = self.generate_hashtags(topic)
        
        metadata = {
            "title": title,
            "description": description,
            "tags": hashtags,
            "category_id": self._get_category_id(topic.get('category', 'entertainment')),
            "privacy_status": "private",  # Default to private for review
            "made_for_kids": False
        }
        
        self.logger.info(f"Generated metadata: {title[:50]}...")
        
        return metadata
    
    def generate_title(self, topic: dict, max_length: int = 100) -> str:
        """Generate YouTube video title"""
        
        topic_title = topic.get('topic', '')
        
        prompt = f"""Generate a catchy YouTube Shorts title (max {max_length} characters).

Topic: {topic_title}
Hook: {topic.get('hook', '')}

Requirements:
- Maximum {max_length} characters
- Attention-grabbing
- Use numbers or power words
- Include relevant keywords
- Don't use clickbait

Return ONLY the title, nothing else."""

        title = self._call_llm(prompt, max_length + 20)
        
        # Fallback
        if not title or len(title) > max_length:
            title = topic_title[:max_length]
        
        return title.strip()
    
    def generate_description(self, topic: dict, script: str = None, 
                           max_length: int = 1000) -> str:
        """Generate video description"""
        
        topic_title = topic.get('topic', '')
        
        prompt = f"""Generate a YouTube video description (max {max_length} characters).

Topic: {topic_title}

Include:
- Brief summary of content
- Call to action
- Relevant keywords for SEO
- Timestamps if applicable
- Links to social media (placeholder)

Return ONLY the description, nothing else."""

        description = self._call_llm(prompt, max_length // 2)
        
        # Fallback
        if not description:
            description = f"""Video about {topic_title}

Like, comment, and subscribe for more!

#Shorts #YouTube #Trending"""

        # Ensure not too long
        if len(description) > max_length:
            description = description[:max_length - 3] + "..."
        
        return description.strip()
    
    def generate_hashtags(self, topic: dict, count: int = 10) -> List[str]:
        """Generate hashtags for video"""
        
        # Use provided hashtags if available
        provided = topic.get('hashtags', [])
        
        if provided:
            return provided[:count]
        
        # Generate from topic
        category = topic.get('category', 'general')
        
        prompt = f"""Generate {count} YouTube hashtags for this video.

Category: {category}
Topic: {topic.get('topic', '')}

Return as comma-separated list: #tag1, #tag2, #tag3"""

        result = self._call_llm(prompt, count * 15)
        
        if not result:
            # Fallback hashtags
            return ['#Shorts', '#YouTube', '#Trending', '#Viral', '#FYP']
        
        # Parse hashtags
        hashtags = [h.strip() for h in result.split(',') if h.strip().startswith('#')]
        
        return hashtags[:count]
    
    def _call_llm(self, prompt: str, max_tokens: int) -> str:
        """Call LLM API"""
        
        api_key = self.openai_config.get('api_key')
        base_url = self.openai_config.get('base_url', 'https://api.openai.com/v1')
        model = self.openai_config.get('model', 'gpt-4')
        
        if not api_key:
            return ""
        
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
                        {"role": "system", "content": "You are a YouTube marketing expert."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": max_tokens
                },
                timeout=20
            )
            
            response.raise_for_status()
            
            content = response.json()['choices'][0]['message']['content']
            return content.strip()
            
        except Exception as e:
            self.logger.error(f"LLM API error: {str(e)}")
            return ""
    
    def _get_category_id(self, category: str) -> str:
        """Get YouTube category ID"""
        
        categories = {
            "tech": "28",      # Science & Technology
            "education": "27", # Education
            "entertainment": "24",  # Entertainment
            "lifestyle": "22", # People & Blogs
            "motivation": "22",     # People & Blogs
            "gaming": "20",    # Gaming
            "news": "25",      # News & Politics
            "comedy": "34",    # Comedy
            "music": "10",     # Music
        }
        
        return categories.get(category.lower(), "22")  # Default: People & Blogs
