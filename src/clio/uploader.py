"""File upload functionality for Clio SDK"""

import asyncio
import httpx
from pathlib import Path
from typing import Optional, Tuple
import logging

from .exceptions import ClioUploadError

logger = logging.getLogger(__name__)


class Uploader:
    def __init__(self, config):
        self.config = config
    
    async def upload_file(
        self,
        file_path: Path,
        presigned_url: str,
        content_type: str = "video/mp4"
    ) -> bool:
        """Upload a file to S3 using presigned URL"""
        logger.info(f"📤 Starting upload of {file_path.name} ({file_path.stat().st_size} bytes)")
        
        if not file_path.exists():
            raise ClioUploadError(f"File not found: {file_path}")
        
        async with httpx.AsyncClient(timeout=300) as client:
            for attempt in range(self.config.retry_attempts):
                try:
                    logger.info(f"📤 Upload attempt {attempt + 1} for {file_path.name}")
                    with open(file_path, 'rb') as f:
                        file_content = f.read()
                    
                    response = await client.put(
                        presigned_url,
                        content=file_content,
                        headers={"Content-Type": content_type}
                    )
                    
                    logger.info(f"📤 Upload response: Status {response.status_code}")
                    if response.status_code == 200:
                        logger.info(f"✅ Successfully uploaded {file_path.name}")
                        return True
                    else:
                        logger.warning(
                            f"❌ Upload attempt {attempt + 1} failed with status {response.status_code}: {response.text}"
                        )
                
                except Exception as e:
                    logger.error(f"Upload attempt {attempt + 1} failed: {e}")
                    if attempt == self.config.retry_attempts - 1:
                        if self.config.raise_on_error:
                            raise ClioUploadError(f"Failed to upload {file_path.name}: {e}")
                        return False
                
                # Wait before retry
                if attempt < self.config.retry_attempts - 1:
                    await asyncio.sleep(2 ** attempt)
        
        return False
    
    async def upload_files(
        self,
        video_path: Optional[Path],
        trace_path: Optional[Path],
        video_url: Optional[str],
        trace_url: Optional[str]
    ) -> Tuple[bool, bool]:
        """Upload video and trace files concurrently"""
        logger.info(f"🚀 Starting file uploads...")
        logger.info(f"🎥 Video path: {video_path}")
        logger.info(f"📊 Trace path: {trace_path}")
        
        tasks = []
        
        if video_path and video_url:
            logger.info(f"🎥 Adding video upload task for {video_path}")
            tasks.append(self.upload_file(video_path, video_url, "video/webm"))
        
        if trace_path and trace_url:
            logger.info(f"📊 Adding trace upload task for {trace_path}")
            tasks.append(self.upload_file(trace_path, trace_url, "application/zip"))
        
        if not tasks:
            logger.warning("⚠️ No upload tasks created - no files or URLs provided")
            return False, False
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        video_success = False
        trace_success = False
        
        if video_path and video_url:
            video_success = results[0] is True
        
        if trace_path and trace_url:
            idx = 1 if (video_path and video_url) else 0
            trace_success = results[idx] is True
        
        return video_success, trace_success