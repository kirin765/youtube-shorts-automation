"""
Thumbnail Generator - Generate thumbnails for Shorts
"""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont
from typing import Optional
from .logger import PipelineLogger

class ThumbnailGenerator:
    """Generate thumbnails for YouTube Shorts"""
    
    def __init__(self, config: dict, logger: PipelineLogger):
        self.config = config
        self.logger = logger
        self.folders = config.get('folders', {})
        
    def generate(self, video_path: str, title: str = None,
                 output_filename: str = None) -> Optional[str]:
        """Generate thumbnail from video frame"""
        
        thumbnail_folder = self.folders.get('thumbnails', '/project/thumbnails')
        os.makedirs(thumbnail_folder, exist_ok=True)
        
        if output_filename is None:
            output_filename = f"thumb_{int(os.times().elapsed * 1000)}.jpg"
        
        output_path = os.path.join(thumbnail_folder, output_filename)
        
        # Extract frame from video
        frame_path = self._extract_frame(video_path)
        
        if not frame_path:
            self.logger.error("Failed to extract frame from video")
            return None
        
        try:
            # Open and process image
            img = Image.open(frame_path)
            
            # Resize to 1080x1920 (YouTube Shorts)
            img = img.resize((1080, 1920), Image.Resampling.LANCZOS)
            
            # Add overlay
            img = self._add_overlay(img, title)
            
            # Save thumbnail
            img.save(output_path, 'JPEG', quality=95)
            
            # Cleanup frame
            if os.path.exists(frame_path):
                os.remove(frame_path)
            
            self.logger.info(f"Thumbnail generated: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Thumbnail generation failed: {str(e)}")
            return None
    
    def _extract_frame(self, video_path: str) -> Optional[str]:
        """Extract a frame from video"""
        
        temp_folder = self.folders.get('temp', '/project/temp')
        frame_path = os.path.join(temp_folder, "frame.jpg")
        
        try:
            # Extract frame at 1 second
            cmd = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-ss', '00:00:01',
                '-vframes', '1',
                '-q:v', '2',
                frame_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0 and os.path.exists(frame_path):
                return frame_path
            else:
                self.logger.error(f"Frame extraction failed: {result.stderr}")
                return None
                
        except Exception as e:
            self.logger.error(f"Frame extraction error: {str(e)}")
            return None
    
    def _add_overlay(self, img: Image.Image, title: str = None) -> Image.Image:
        """Add text overlay to image"""
        
        draw = ImageDraw.Draw(img)
        
        # Semi-transparent dark overlay at bottom
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        
        # Bottom 30% for text
        overlay_draw.rectangle(
            [(0, img.height * 0.7), (img.width, img.height)],
            fill=(0, 0, 0, 180)
        )
        
        img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
        draw = ImageDraw.Draw(img)
        
        # Add title text if provided
        if title:
            # Try to load a font, fallback to default
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
                font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
            except:
                font = ImageFont.load_default()
                font_small = ImageFont.load_default()
            
            # Draw title
            # Split title into lines
            max_chars = 30
            words = title.split()
            lines = []
            current_line = []
            
            for word in words:
                if len(' '.join(current_line + [word])) <= max_chars:
                    current_line.append(word)
                else:
                    if current_line:
                        lines.append(' '.join(current_line))
                    current_line = [word]
            
            if current_line:
                lines.append(' '.join(current_line))
            
            # Draw each line
            y_offset = img.height * 0.72
            
            for line in lines[:4]:  # Max 4 lines
                draw.text((50, y_offset), line, font=font, fill=(255, 255, 255, 255))
                y_offset += 70
            
            # Add #Shorts tag
            draw.text((50, y_offset + 20), "#Shorts", font=font_small, fill=(255, 200, 0, 255))
        
        return img
    
    def generate_from_text(self, text: str, output_filename: str = None) -> Optional[str]:
        """Generate thumbnail from text only"""
        
        thumbnail_folder = self.folders.get('thumbnails', '/project/thumbnails')
        os.makedirs(thumbnail_folder, exist_ok=True)
        
        if output_filename is None:
            output_filename = f"text_thumb_{int(os.times().elapsed * 1000)}.jpg"
        
        output_path = os.path.join(thumbnail_folder, output_filename)
        
        try:
            # Create gradient background
            img = Image.new('RGB', (1080, 1920), color=(30, 30, 30))
            
            draw = ImageDraw.Draw(img)
            
            # Add gradient effect
            for y in range(1920):
                color_value = int(30 + (y / 1920) * 30)
                draw.rectangle([(0, y), (1080, y + 1)], 
                             fill=(color_value, color_value, color_value + 20))
            
            # Add text
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80)
            except:
                font = ImageFont.load_default()
            
            # Draw centered text
            lines = []
            words = text.split()
            current_line = []
            
            for word in words:
                if len(' '.join(current_line + [word])) <= 20:
                    current_line.append(word)
                else:
                    lines.append(' '.join(current_line))
                    current_line = [word]
            
            if current_line:
                lines.append(' '.join(current_line))
            
            # Calculate vertical center
            line_height = 100
            total_height = len(lines) * line_height
            start_y = (1920 - total_height) // 2
            
            for i, line in enumerate(lines[:8]):
                y = start_y + i * line_height
                draw.text((540, y), line, font=font, fill=(255, 255, 255), anchor="mm")
            
            img.save(output_path, 'JPEG', quality=95)
            
            self.logger.info(f"Text thumbnail generated: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Text thumbnail failed: {str(e)}")
            return None
