"""S3 storage service for managing PDF files."""

import logging
from pathlib import Path
from typing import Optional
import boto3
from botocore.exceptions import ClientError
from src.config import settings

logger = logging.getLogger(__name__)


class S3StorageService:
    """Service for managing PDF storage in S3."""

    def __init__(self):
        """Initialize S3 client."""
        try:
            # Initialize S3 client
            if settings.aws_access_key_id and settings.aws_secret_access_key:
                self.s3_client = boto3.client(
                    "s3",
                    region_name=settings.aws_region,
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                )
            else:
                # Use default credentials (IAM role, environment, etc.)
                self.s3_client = boto3.client("s3", region_name=settings.aws_region)

            self.bucket_name = settings.s3_bucket_name
            logger.info(f"S3 client initialized for bucket: {self.bucket_name}")

        except Exception as e:
            logger.warning(f"S3 client initialization failed: {str(e)}. S3 features will be disabled.")
            self.s3_client = None

    def upload_paper(self, file_path: str, paper_id: str) -> Optional[str]:
        """
        Upload paper to S3.

        Args:
            file_path: Local path to PDF file
            paper_id: Unique paper identifier

        Returns:
            S3 key of uploaded file, or None if upload fails
        """
        if not self.s3_client:
            logger.warning("S3 client not available, skipping upload")
            return None

        try:
            s3_key = f"papers/{paper_id}.pdf"
            
            self.s3_client.upload_file(
                Filename=file_path,
                Bucket=self.bucket_name,
                Key=s3_key,
                ExtraArgs={
                    "ContentType": "application/pdf",
                    "Metadata": {"paper_id": paper_id},
                },
            )

            logger.info(f"Uploaded paper to S3: {s3_key}")
            return s3_key

        except Exception as e:
            # boto3 may raise S3UploadFailedError, ClientError, or endpoint-related exceptions.
            # Upload is optional for local/dev runs, so return None instead of failing the pipeline.
            logger.warning(f"S3 upload skipped due to error: {str(e)}")
            return None

    def download_paper(self, paper_id: str, local_path: str) -> bool:
        """
        Download paper from S3.

        Args:
            paper_id: Paper identifier
            local_path: Local path to save file

        Returns:
            True if successful, False otherwise
        """
        if not self.s3_client:
            logger.warning("S3 client not available")
            return False

        try:
            s3_key = f"papers/{paper_id}.pdf"

            self.s3_client.download_file(
                Bucket=self.bucket_name, Key=s3_key, Filename=local_path
            )

            logger.info(f"Downloaded paper from S3: {s3_key}")
            return True

        except ClientError as e:
            logger.error(f"Failed to download from S3: {str(e)}")
            return False

    def generate_presigned_url(self, paper_id: str, expiration: int = 3600) -> Optional[str]:
        """
        Generate presigned URL for temporary access.

        Args:
            paper_id: Paper identifier
            expiration: URL expiration time in seconds (default: 1 hour)

        Returns:
            Presigned URL or None if generation fails
        """
        if not self.s3_client:
            return None

        try:
            s3_key = f"papers/{paper_id}.pdf"

            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": s3_key},
                ExpiresIn=expiration,
            )

            logger.info(f"Generated presigned URL for {paper_id}")
            return url

        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {str(e)}")
            return None

    def delete_paper(self, paper_id: str) -> bool:
        """
        Delete paper from S3.

        Args:
            paper_id: Paper identifier

        Returns:
            True if successful, False otherwise
        """
        if not self.s3_client:
            return False

        try:
            s3_key = f"papers/{paper_id}.pdf"

            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)

            logger.info(f"Deleted paper from S3: {s3_key}")
            return True

        except ClientError as e:
            logger.error(f"Failed to delete from S3: {str(e)}")
            return False

    def paper_exists(self, paper_id: str) -> bool:
        """
        Check if paper exists in S3.

        Args:
            paper_id: Paper identifier

        Returns:
            True if exists, False otherwise
        """
        if not self.s3_client:
            return False

        try:
            s3_key = f"papers/{paper_id}.pdf"

            self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True

        except ClientError:
            return False
