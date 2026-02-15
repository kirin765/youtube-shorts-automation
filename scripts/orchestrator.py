"""
Main Orchestrator - YouTube Shorts Pipeline Controller
"""
import os
import sys
import time
import argparse
from datetime import datetime
import yaml
import traceback

from .logger import PipelineLogger
from .topic_generator import TopicGenerator
from .script_generator import ScriptGenerator
from .tts_generator import TTSGenerator
from .video_fetcher import VideoFetcher
from .video_assembler import VideoAssembler
from .thumbnail_generator import ThumbnailGenerator
from .metadata_generator import MetadataGenerator
from .youtube_uploader import YouTubeUploader


class Orchestrator:
    """Main pipeline orchestrator"""
    
    def __init__(self, config_path: str = None):
        # Load configuration
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(__file__), 
                '..', 'config.yaml'
            )
        
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Setup logger
        self.logger = PipelineLogger(self.config)
        
        # Initialize components
        self.topic_gen = TopicGenerator(self.config, self.logger)
        self.script_gen = ScriptGenerator(self.config, self.logger)
        self.tts_gen = TTSGenerator(self.config, self.logger)
        self.video_fetch = VideoFetcher(self.config, self.logger)
        self.assembler = VideoAssembler(self.config, self.logger)
        self.thumbnail_gen = ThumbnailGenerator(self.config, self.logger)
        self.metadata_gen = MetadataGenerator(self.config, self.logger)
        self.uploader = YouTubeUploader(self.config, self.logger)
        
        # Pipeline state
        self.state = {
            'topic': None,
            'script': None,
            'audio_path': None,
            'video_path': None,
            'output_path': None,
            'thumbnail_path': None,
            'metadata': None,
            'video_id': None,
            'errors': []
        }
    
    def run(self, generate_only: bool = False, upload_only: bool = False) -> dict:
        """Run full pipeline"""
        
        self.logger.log_step("Pipeline", "start", f"Starting at {datetime.now()}")
        
        start_time = time.time()
        
        try:
            if upload_only:
                # Resume from previous run
                self._load_state()
            else:
                # Full pipeline
                self._run_generation()
            
            if not generate_only and self.state.get('output_path'):
                self._run_upload()
            
            # Save state
            self._save_state()
            
            elapsed = time.time() - start_time
            self.logger.log_step("Pipeline", "success", f"Completed in {elapsed:.1f}s")
            
            return {
                'success': True,
                'video_id': self.state.get('video_id'),
                'output_path': self.state.get('output_path'),
                'elapsed': elapsed
            }
            
        except Exception as e:
            self.logger.error(f"Pipeline failed: {str(e)}", exc_info=True)
            self.state['errors'].append(str(e))
            self._save_state()
            
            return {
                'success': False,
                'error': str(e),
                'errors': self.state.get('errors', [])
            }
    
    def _run_generation(self):
        """Run generation steps"""
        
        # Step 1: Generate topic
        self.logger.log_step("Topic Generation", "start")
        start = time.time()
        
        topics = self.topic_gen.generate_topics()
        topic = self.topic_gen.select_topic(topics)
        self.state['topic'] = topic
        
        self.logger.info(f"Selected topic: {topic.get('topic')}")
        self.logger.log_execution_time("Topic Generation", start)
        
        # Step 2: Generate script
        self.logger.log_step("Script Generation", "start")
        start = time.time()
        
        script = self.script_gen.generate_script(topic)
        self.state['script'] = script
        
        self.logger.info(f"Generated script: {len(script.split())} words")
        self.logger.log_execution_time("Script Generation", start)
        
        # Step 3: Generate TTS
        self.logger.log_step("TTS Generation", "start")
        start = time.time()
        
        audio_path = self.tts_gen.generate(script)
        
        if not audio_path:
            raise Exception("TTS generation failed")
        
        audio_duration = self.tts_gen.get_duration(audio_path)
        self.state['audio_path'] = audio_path
        
        self.logger.info(f"Audio duration: {audio_duration:.2f}s")
        self.logger.log_execution_time("TTS Generation", start)
        
        # Step 4: Fetch video
        self.logger.log_step("Video Fetch", "start")
        start = time.time()
        
        video_path = self.video_fetch.fetch_for_script(script, audio_duration)
        
        if not video_path:
            raise Exception("Video fetch failed")
        
        self.state['video_path'] = video_path
        self.logger.log_execution_time("Video Fetch", start)
        
        # Step 5: Assemble video
        self.logger.log_step("Video Assembly", "start")
        start = time.time()
        
        output_path = self.assembler.assemble(
            video_path,
            audio_path,
            add_subtitles=True,
            script=script
        )
        
        if not output_path:
            raise Exception("Video assembly failed")
        
        self.state['output_path'] = output_path
        self.logger.log_execution_time("Video Assembly", start)
        
        # Step 6: Generate thumbnail
        self.logger.log_step("Thumbnail Generation", "start")
        start = time.time()
        
        topic_title = topic.get('topic', '')
        thumbnail_path = self.thumbnail_gen.generate(output_path, topic_title)
        
        if thumbnail_path:
            self.state['thumbnail_path'] = thumbnail_path
        
        self.logger.log_execution_time("Thumbnail Generation", start)
        
        # Step 7: Generate metadata
        self.logger.log_step("Metadata Generation", "start")
        start = time.time()
        
        metadata = self.metadata_gen.generate(topic, script)
        self.state['metadata'] = metadata
        
        self.logger.log_execution_time("Metadata Generation", start)
    
    def _run_upload(self):
        """Run upload step"""
        
        # Authenticate
        self.logger.log_step("YouTube Auth", "start")
        
        if not self.uploader.authenticate():
            raise Exception("YouTube authentication failed")
        
        self.logger.log_step("YouTube Auth", "success")
        
        # Upload video
        self.logger.log_step("YouTube Upload", "start")
        start = time.time()
        
        video_id = self.uploader.upload(
            self.state['output_path'],
            self.state['metadata']
        )
        
        if not video_id:
            raise Exception("YouTube upload failed")
        
        self.state['video_id'] = video_id
        self.logger.log_execution_time("YouTube Upload", start)
        
        # Upload thumbnail
        if self.state.get('thumbnail_path'):
            self.uploader.set_thumbnail(video_id, self.state['thumbnail_path'])
    
    def _save_state(self):
        """Save pipeline state"""
        
        state_file = os.path.join(
            self.config.get('folders', {}).get('logs', '/project/logs'),
            'pipeline_state.json'
        )
        
        # Don't save large objects
        save_state = {k: v for k, v in self.state.items() 
                     if k not in ['script']}
        
        with open(state_file, 'w') as f:
            json.dump(save_state, f, indent=2, default=str)
    
    def _load_state(self):
        """Load pipeline state"""
        
        state_file = os.path.join(
            self.config.get('folders', {}).get('logs', '/project/logs'),
            'pipeline_state.json'
        )
        
        if os.path.exists(state_file):
            with open(state_file, 'r') as f:
                self.state = json.load(f)
        
        if not self.state.get('output_path'):
            raise Exception("No previous output found. Run full pipeline first.")


def main():
    """CLI entry point"""
    
    parser = argparse.ArgumentParser(description='YouTube Shorts Pipeline')
    parser.add_argument('--run', action='store_true', help='Run full pipeline')
    parser.add_argument('--generate-only', action='store_true', help='Generate only (no upload)')
    parser.add_argument('--upload-only', action='store_true', help='Upload only (resume previous)')
    parser.add_argument('--config', type=str, help='Path to config.yaml')
    
    args = parser.parse_args()
    
    orchestrator = Orchestrator(args.config)
    
    if args.run or args.generate_only or args.upload_only:
        result = orchestrator.run(
            generate_only=args.generate_only,
            upload_only=args.upload_only
        )
        
        if result['success']:
            print(f"\n✅ Pipeline completed successfully!")
            if result.get('video_id'):
                print(f"📺 Video ID: {result['video_id']}")
            if result.get('output_path'):
                print(f"📁 Output: {result['output_path']}")
        else:
            print(f"\n❌ Pipeline failed: {result.get('error')}")
            sys.exit(1)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
