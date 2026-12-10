"""Document Management API endpoints"""
import logging
from fastapi import APIRouter, HTTPException, Depends, Path, File, Form, UploadFile
from fastapi.responses import StreamingResponse
from datetime import datetime

# Adjust imports based on your exact folder structure
from ..models import (
    DocumentResponse,
    DocumentListResponse,
    DocumentUrlResponse,
    SimpleAPIResponse,
    DocumentModel
)
from ..services.minio_service import MinioService
from ..services.pg_service import PostgreSQLService
from ..services.auth_service import get_current_user_dependency

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["document-management"])

# Initialize MinIO service
minio_service = MinioService()
pg_service = PostgreSQLService()

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(..., description="The document file to upload"),
    current_user: dict = Depends(get_current_user_dependency)
):
    try:
        # Get file size
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)

        # Upload file
        success = minio_service.upload_file(
            filename=file.filename,
            file_stream=file.file,
            file_size=file_size,
            content_type=file.content_type
        )

        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to upload document to storage"
            )

        return DocumentResponse(
            responseCode="2005312102",  # sesuaikan tipe dengan model
            document=DocumentModel(
                filename=file.filename,
                size=file_size
            ),
            message="Document uploaded successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while uploading document"
        )


@router.get("", response_model=DocumentListResponse)
async def get_all_documents(
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Get all documents

    - Returns a list of all documents stored in the MinIO bucket
    """
    try:
        documents_list = minio_service.list_files()
        
        # Parse into Pydantic models
        parsed_documents = [DocumentModel(**doc) for doc in documents_list]

        return DocumentListResponse(
            documents=parsed_documents,
            total_count=len(parsed_documents),
            message="Documents retrieved successfully"
        )
    except Exception as e:
        logger.error(f"Error retrieving all documents: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while retrieving documents"
        )


@router.get("/{filename}/download")
async def download_document(
    filename: str = Path(..., description="The exact filename of the document"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Stream a document directly from MinIO as a browser download.
    """
    try:
        obj = minio_service.get_file_stream(filename)

        def stream_file():
            try:
                while True:
                    chunk = obj.read(1024 * 1024)
                    if not chunk:
                        break
                    yield chunk
            finally:
                obj.close()
                obj.release_conn()

        return StreamingResponse(
            stream_file(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception as e:
        logger.error(f"Error downloading document: {e}")
        raise HTTPException(status_code=500, detail="Internal server error while downloading document")


@router.get("/{filename}/url", response_model=DocumentUrlResponse)
async def get_document_url(
    filename: str = Path(..., description="The exact filename of the document"),
    download: bool = False,
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Get a temporary presigned URL to view or download a document

    - **filename**: Name of the file to retrieve
    - **download**: If true, forces the browser to download instead of opening inline
    - Returns a secure, temporary URL valid for 1 hour
    """
    try:
        url = minio_service.get_presigned_url(filename, download)
        
        if not url:
            raise HTTPException(
                status_code=404,
                detail=f"Could not generate URL for {filename}. It may not exist."
            )

        return DocumentUrlResponse(
            filename=filename,
            url=url,
            message="Presigned URL generated successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating URL for {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while generating document URL"
        )


@router.delete("/{filename}", response_model=SimpleAPIResponse)
async def delete_document(
    filename: str = Path(..., description="The exact filename of the document to delete"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Delete a document from MinIO

    - **filename**: Name of the file to delete
    - Returns a success message
    """
    try:
        success = minio_service.delete_file(filename)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to delete {filename} from storage"
            )

        return SimpleAPIResponse(
            success=True,
            message=f"Document '{filename}' deleted successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting document {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while deleting document"
        )
