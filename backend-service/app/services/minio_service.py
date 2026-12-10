import os
import logging
from datetime import timedelta
from minio import Minio
from minio.error import S3Error
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables
# load_dotenv()

MINIO_SERVER = os.getenv("MINIO_SERVER", "localhost:9000")
MINIO_ID     = os.getenv("MINIO_ID", "admin")
MINIO_KEY    = os.getenv("MINIO_KEY", "password123")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "sidik-dokumen-caseid")

from minio import Minio




class MinioService:
    def __init__(self):
        try:
            self.client = Minio(
                MINIO_SERVER,
                access_key=MINIO_ID,
                secret_key=MINIO_KEY,
                secure=True  # Set to True if using HTTPS in production
            )
            self.bucket_name = MINIO_BUCKET
            self._ensure_bucket_exists()
        except Exception as e:
            logger.error(f"Failed to initialize MinIO client: {e}")
            raise



    def _ensure_bucket_exists(self):
        """Ensure the target bucket exists on startup."""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Bucket '{self.bucket_name}' created!")
        except S3Error as e:
            logger.error(f"MinIO Error ensuring bucket exists: {e}")
            raise

    def upload_file(self, filename: str, file_stream, file_size: int, content_type: str) -> bool:
        try:
            self.client.put_object(
                self.bucket_name,
                filename,
                file_stream,
                length=file_size,
                content_type=content_type
            )
            return True
        except S3Error as e:
            logger.error(f"Failed to upload {filename}: {e}")
            return False

    def list_files(self) -> list:
        try:
            objects = self.client.list_objects(self.bucket_name)
            return [{"filename": obj.object_name, "size": obj.size} for obj in objects]
        except S3Error as e:
            logger.error(f"Failed to list objects: {e}")
            raise

    def get_file_stream(self, filename: str):
        try:
            return self.client.get_object(self.bucket_name, filename)
        except S3Error as e:
            logger.error(f"Failed to open stream for {filename}: {e}")
            raise

    def get_presigned_url(self, filename: str, download: bool = False) -> str:
        try:
            # 1. Determine disposition based on the 'download' flag
            disposition = "attachment" if download else "inline"
            
            # 2. Dynamically handle content type (defaulting to PDF since it's common for inline tabs)
            content_type = "application/pdf" 
            
            response_headers = {
                "response-content-disposition": f"{disposition}; filename=\"{filename.split('/')[-1]}\"",
                "response-content-type": content_type
            }

            # 3. Use dynamic bucket and filename based on your MinIO path structure
            url = self.client.presigned_get_object(
                bucket_name='sidik', 
                object_name=f"{filename}",
                expires=timedelta(hours=1),
                response_headers=response_headers
            )
            return url
            
        except S3Error as e:
            logger.error(f"Failed to generate URL for {filename}: {e}")
            raise


    def delete_file(self, filename: str) -> bool:
        try:
            self.client.remove_object(self.bucket_name, filename)
            return True
        except S3Error as e:
            logger.error(f"Failed to delete {filename}: {e}")
            return False
