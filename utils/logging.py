"""
Simple colored logging utilities.
"""

import logging
import sys


class ColoredFormatter(logging.Formatter):
    """Simple colored console formatter."""
    
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green  
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m',       # Reset
    }
    
    def format(self, record):
        level_color = self.COLORS.get(record.levelname, '')
        reset_color = self.COLORS['RESET']
        
        original_levelname = record.levelname
        record.levelname = f"{level_color}{record.levelname}{reset_color}"
        
        formatted = super().format(record)
        record.levelname = original_levelname
        
        return formatted


def setup_colored_logging():
    """Setup simple colored logging."""
    # Setup console handler with colors
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(ColoredFormatter(
        '%(levelname)-16s | %(name)-35s | %(message)s'
    ))
    
    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        handlers=[console_handler],
        force=True
    )
    
    # Suppress verbose third-party logging
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('openai').setLevel(logging.WARNING)
    logging.getLogger('playwright').setLevel(logging.WARNING)