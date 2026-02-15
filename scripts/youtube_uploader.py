"""
YouTube Uploader - Upload videos to YouTube using Data API v3
"""
import os
import json
import pickle
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from typing import Dict, Optional
from .logger import PipelineLogger

class YouTubeUploader:
    """Upload videos to YouTube"""
    
    SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.youtube_config = config.get('youtube', {})
        self._service = None
        
    @property
    def service(self):
        """Lazy load YouTube service"""
        if self._service is None:
            self._service = self._get_service()
        return self._service
    
    def authenticate(self, credentials_file: str = None) -> bool:
        """Authenticate with YouTube API"""
        
        token_file = self.youtube_config.get('token_file', 'credentials/youtube-token.json')
        creds_file = credentials_file or self.youtube_config.get('credentials_file', 'credentials/youtube-credentials.json')
        
        # Create credentials directory
        os.makedirs(os.path.dirname(token_file), exist_ok=True)
        
        credentials = None
        
        # Load existing token
        if os.path.exists(token_file):
            try:
                with open(token_file, 'rb') as f:
                    credentials = pickle.load(f)
            except:
                credentials = None
        
        # Check if credentials are valid
        if credentials and credentials.valid:
            self.logger.info("Using existing YouTube credentials")
            return True
        
        # Check for refresh token
        refresh_token = self.youtube_config.get('refresh_token')
        
        if refresh_token:
            self.logger.info("Authenticating with refresh token")
            return self._authenticate_with_refresh(refresh_token)
        
        # Need to run OAuth flow
        if not os.path.exists(creds_file):
            self.logger.error(f"Credentials file not found: {creds_file}")
            self.logger.info("Please download OAuth credentials from Google Cloud Console")
            return False
        
        try:
            self.logger.info("Starting OAuth flow...")
            
            flow = InstalledAppFlow.from_client_secrets_file(
                creds_file, self.SCOPES)
            
            credentials = flow.run_local_server(
                port=8080,
                prompt='consent',
                access_type='offline'
            )
            
            # Save credentials
            with open(token_file, 'wb') as f:
                pickle.dump(credentials, f)
            
            self.logger.info("YouTube authentication successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Authentication failed: {str(e)}")
            return False
    
    def _authenticate_with_refresh(self, refresh_token: str) -> bool:
        """Authenticate using refresh token"""
        
        try:
            credentials = Credentials(
                None,
                refresh_token=refresh_token,
                token=None,
                scopes=self.SCOPES
            )
            
            credentials.refresh(Request())
            
            token_file = self.youtube_config.get('token_file', 'credentials/youtube-token.json')
            os.makedirs(os.path.dirname(token_file), exist_ok=True)
            
            with open(token_file, 'wb') as f:
                pickle.dump(credentials, f)
            
            self.logger.info("Refresh token authentication successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Refresh token auth failed: {str(e)}")
            return False
    
    def _get_service(self):
        """Get YouTube API service"""
        
        token_file = self.youtube_config.get('token_file', 'credentials/youtube-token.json')
        
        credentials = None
        
        if os.path.exists(token_file):
            try:
                with open(token_file, 'rb') as f:
                    credentials = pickle.load(f)
            except Exception as e:
                self.logger.error(f"Failed to load credentials: {str(e)}")
                return None
        
        if not credentials or not credentials.valid:
            if not self.authenticate():
                return None
        
        return build('youtube', 'v3', credentials=credentials, cache_discovery=False)
    
    def upload(self, video_path: str, metadata: Dict) -> Optional[str]:
        """Upload video to YouTube"""
        
        if not self.service:
            self.logger.error("YouTube service not available")
            return None
        
        if not os.path.exists(video_path):
            self.logger.error(f"Video file not found: {video_path}")
            return None
        
        self.logger.info(f"Uploading: {metadata.get('title', 'Untitled')}")
        
        try:
            # Create snippet
            snippet = {
                'title': metadata.get('title', 'Untitled'),
                'description': metadata.get('description', ''),
                'tags': metadata.get('tags', [])[:15],  # Max 15 tags
                'categoryId': metadata.get('category_id', '22'),
                'defaultLanguage': 'en'
            }
            
            # Create status
            status = {
                'privacyStatus': metadata.get('privacy_status', 'private'),
                'madeForKids': metadata.get('made_for_kids', False),
                'selfDeclaredMadeForKids': metadata.get('made_for_kids', False)
            }
            
            # Create insert request
            request_body = {
                'snippet': snippet,
                'status': status
            }
            
            # Create media upload
            media = MediaFileUpload(
                video_path,
                chunksize=-1,
                resumable=True
            )
            
            # Execute upload
            request = self.service.videos().insert(
                part='snippet,status',
                body=request_body,
                media_body=media
            )
            
            # Upload with progress
            response = self._upload_with_progress(request)
            
            if response:
                video_id = response.get('id')
                self.logger.info(f"Upload successful! Video ID: {video_id}")
                return video_id
            else:
                self.logger.error("Upload failed")
                return None
                
        except Exception as e:
            self.logger.error(f"Upload error: {str(e)}", exc_info=True)
            return None
    
    def _upload_with_progress(self, request, chunk_size: int = 5 * 1024 * 1024):
        """Upload with progress tracking"""
        
        response = None
        while response is None:
            status, response = request.next_chunk()
            
            if status:
                progress = int(status.progress() * 100)
                self.logger.info(f"Upload progress: {progress}%")
        
        return response
    
    def set_thumbnail(self, video_id: str, thumbnail_path: str) -> bool:
        """Set thumbnail for uploaded video"""
        
        if not self.service:
            return False
        
        try:
            media = MediaFileUpload(thumbnail_path)
            
            request = self.service.thumbnails().set(
                videoId=video_id,
                media_body=media
            )
            
            request.execute()
            
            self.logger.info(f"Thumbnail set for video: {video_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Thumbnail upload failed: {str(e)}")
            return False
    
    def get_video_status(self, video_id: str) -> Optional[Dict]:
        """Get video status after upload"""
        
        if not self.service:
            return None
        
        try:
            request = self.service.videos().list(
                part='status,statistics',
                id=video_id
            )
            
            response = request.execute()
            
            if response.get('items'):
                return response['items'][0]
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to get video status: {str(e)}")
            return None


def main():
    """CLI for YouTube upload"""
    import argparse
    
    parser = argparse.ArgumentParser(description='YouTube Video Uploader')
    parser.add_argument('--auth', action='store_true', help='Run authentication')
    parser.add_argument('--credentials', type=str, help='Path to credentials.json')
    parser.add_argument('--video', type=str, help='Path to video file')
    parser.add_argument('--title', type=str, help='Video title')
    parser.add_argument('--description', type=str, help='Video description')
    parser.add_argument('--tags', type=str, help='Comma-separated tags')
    
    args = parser.parse_args()
    
    # Load config
    import yaml
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    logger = PipelineLogger(config)
    uploader = YouTubeUploader(config, logger)
    
    if args.auth:
        success = uploader.authenticate(args.credentials)
        if success:
            print("Authentication successful!")
        else:
            print("Authentication failed!")
    
    elif args.video:
        if not uploader.authenticate(args.credentials):
            print("Authentication failed!")
            return
        
        metadata = {
            'title': args.title or 'Test Video',
            'description': args.description or 'Uploaded via CLI',
            'tags': args.tags.split(',') if args.tags else ['#Shorts'],
            'privacy_status': 'private'
        }
        
        video_id = uploader.upload(args.video, metadata)
        
        if video_id:
            print(f"Upload successful! Video ID: {video_id}")
        else:
            print("Upload failed!")


if __name__ == '__main__':
    main()
