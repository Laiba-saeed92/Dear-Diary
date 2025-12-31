import os
from pathlib import Path
from typing import Optional

def validate_audio_file(file_path: str, max_size: int = 10 * 1024 * 1024) -> bool:
    """Validate audio file"""
    if not os.path.exists(file_path):
        return False
    
    file_size = os.path.getsize(file_path)
    if file_size > max_size:
        return False
    
    allowed_extensions = [".mp3", ".wav", ".m4a", ".ogg"]
    file_ext = Path(file_path).suffix.lower()
    
    return file_ext in allowed_extensions

def get_audio_file_info(file_path: str) -> dict:
    """Get audio file information"""
    if not os.path.exists(file_path):
        return {}
    
    return {
        "path": file_path,
        "size": os.path.getsize(file_path),
        "extension": Path(file_path).suffix,
        "exists": True
    }