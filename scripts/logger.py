"""
Logger module for YouTube Shorts Automation
"""
import logging
import os
from datetime import datetime
from pathlib import Path

def setup_logger(name: str, log_file: str = None, level=logging.INFO):
    """Setup logger with file and console handlers"""
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatters
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

def get_logger(name: str, config: dict = None):
    """Get logger with configuration from config.yaml"""
    
    if config is None:
        config = {}
    
    log_folder = config.get('folders', {}).get('logs', '/project/logs')
    os.makedirs(log_folder, exist_ok=True)
    
    log_file = os.path.join(log_folder, f"{name}.log")
    
    return setup_logger(name, log_file)

class PipelineLogger:
    """Pipeline execution logger"""
    
    def __init__(self, config: dict):
        self.config = config
        self.log_folder = config.get('folders', {}).get('logs', '/project/logs')
        os.makedirs(self.log_folder, exist_ok=True)
        
        self.main_logger = get_logger('pipeline', config)
        self.error_logger = get_logger('error', config)
        
    def info(self, message: str):
        self.main_logger.info(message)
        
    def error(self, message: str, exc_info=None):
        self.error_logger.error(message, exc_info=exc_info)
        self.main_logger.error(message)
        
    def warning(self, message: str):
        self.main_logger.warning(message)
        
    def debug(self, message: str):
        self.main_logger.debug(message)
        
    def log_step(self, step: str, status: str, message: str = ""):
        """Log pipeline step"""
        status_icon = {
            'start': '🔄',
            'success': '✅',
            'error': '❌',
            'skip': '⏭️'
        }.get(status, '📌')
        
        msg = f"{status_icon} {step}"
        if message:
            msg += f": {message}"
            
        if status == 'error':
            self.error(msg)
        elif status == 'success':
            self.info(msg)
        else:
            self.info(msg)
            
    def log_execution_time(self, step: str, start_time: float):
        """Log execution time for a step"""
        elapsed = datetime.now().timestamp() - start_time
        self.info(f"⏱️ {step} completed in {elapsed:.2f}s")
