"""
Video Fetcher - Fetch vertical videos from Pexels API
"""
import os
import requests
import json
from pathlib import Path
from typing import List, Dict, Optional
from .logger import PipelineLogger

class VideoFetcher:
    """Fetch videos from Pexels API"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.pexels_config = config.get('pexels', {})
        self.pipeline_config = config.get('pipeline', {})
        self.folders = config.get('folders', {})
        
    def search_videos(self, query: str, min_duration: int = None, 
                      max_duration: int = None, per_page: int = 15) -> List[Dict]:
        """Search for videos on Pexels"""
        
        api_key = self.pexels_config.get('api_key')
        
        if not api_key:
            self.logger.error("No Pexels API key configured")
            return []
        
        if min_duration is None:
            min_duration = self.pipeline_config.get('min_duration', 30)
        if max_duration is None:
            max_duration = self.pipeline_config.get('max_duration', 60)
        
        self.logger.info(f"Searching Pexels for: {query}")
        
        try:
            url = "https://api.pexels.com/videos/search"
            
            headers = {
                "Authorization": api_key
            }
            
            params = {
                "query": query,
                "per_page": per_page,
                "orientation": "portrait",
                "size": "portrait_1080"
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            videos = data.get('videos', [])
            
            # Filter by duration
            filtered = []
            for video in videos:
                duration = video.get('duration', 0)
                if min_duration <= duration <= max_duration:
                    filtered.append(video)
            
            self.logger.info(f"Found {len(filtered)} videos matching duration criteria")
            
            return filtered
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Pexels API error: {str(e)}", exc_info=True)
            return []
    
    def download_video(self, video: Dict, output_filename: str = None) -> Optional[str]:
        """Download video from Pexels"""
        
        video_folder = self.folders.get('video', '/project/video')
        os.makedirs(video_folder, exist_ok=True)
        
        if output_filename is None:
            video_id = video.get('id', 'unknown')
            output_filename = f"pexels_{video_id}.mp4"
        
        output_path = os.path.join(video_folder, output_filename)
        
        # Get download URL
        video_files = video.get('video_files', [])
        
        # Find best quality portrait video
        best_file = None
        for vf in video_files:
            width = vf.get('width', 0)
            height = vf.get('height', 0)
            
            # Prefer vertical (height > width) and 1080p
            if height >= width and height >= 1080:
                best_file = vf
                break
            elif height >= width:
                if best_file is None or vf.get('height', 0) > best_file.get('height', 0):
                    best_file = vf
        
        if not best_file:
            best_file = video_files[0] if video_files else None
            
        if not best_file:
            self.logger.error("No video file found")
            return None
        
        download_url = best_file.get('link')
        
        if not download_url:
            self.logger.error("No download URL found")
            return None
        
        self.logger.info(f"Downloading video from: {download_url}")
        
        try:
            response = requests.get(download_url, timeout=120, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            downloaded = 0
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            if downloaded % (1024 * 1024 * 10) == 0:  # Log every 10MB
                                self.logger.info(f"Download progress: {progress:.1f}%")
            
            self.logger.info(f"Video downloaded: {output_path}")
            
            return output_path
            
        except Exception as e:
            self.logger.error(f"Video download failed: {str(e)}", exc_info=True)
            
            # Clean up partial file
            if os.path.exists(output_path):
                os.remove(output_path)
                
            return None
    
    def fetch_for_script(self, script: str, audio_duration: float = None) -> Optional[str]:
        """Fetch appropriate video for script"""
        
        if audio_duration is None:
            audio_duration = self.pipeline_config.get('max_duration', 60)
        
        # Extract keywords from script for search
        keywords = self._extract_keywords(script)
        
        # Try searches in order of priority
        search_queries = keywords[:3]  # Top 3 keyword sets
        
        for query in search_queries:
            videos = self.search_videos(
                query, 
                min_duration=int(audio_duration - 5),
                max_duration=int(audio_duration + 10)
            )
            
            if videos:
                # Download first matching video
                video_path = self.download_video(videos[0])
                if video_path:
                    return video_path
        
        # Fallback: search with broader terms
        self.logger.info("Trying broader search terms...")
        
        broad_queries = ["background", "abstract", "nature", "technology"]
        
        for query in broad_queries:
            videos = self.search_videos(query, min_duration=30, max_duration=60)
            
            if videos:
                video_path = self.download_video(videos[0])
                if video_path:
                    return video_path
        
        self.logger.error("No suitable video found")
        return None
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract search keywords from script"""
        
        # Simple keyword extraction
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'is', 'are', 'was', 'were',
                     'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from',
                     'this', 'that', 'these', 'those', 'it', 'you', 'we', 'they',
                     'i', 'my', 'your', 'our', 'their', 'what', 'how', 'why', 'when',
                     'will', 'can', 'could', 'should', 'would', 'be', 'been', 'being',
                     'have', 'has', 'had', 'do', 'does', 'did', 'just', 'like', 'get'}
        
        words = text.lower().split()
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        # Create search queries from keywords
        queries = []
        
        # Single important words
        important = [w for w in keywords if len(w) > 5]
        
        for word in important[:5]:
            queries.append(word)
        
        # Pairs
        for i in range(len(important) - 1):
            queries.append(f"{important[i]} {important[i+1]}")
        
        return queries[:10]
