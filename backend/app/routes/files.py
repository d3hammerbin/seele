#!/usr/bin/env python3
"""
File management routes for Seele Resource Management System.

This module provides endpoints for file operations including:
- File upload and download
- File metadata management
- File size and type validation
"""

import os
import shutil
from pathlib import Path
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.resource import ResourceResponse
from app.services.resource import ResourceService
from app.core.logging import logger

router = APIRouter()

# Allowed file extensions and MIME types
ALLOWED_EXTENSIONS = {
    '.txt', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg',
    '.mp3', '.wav', '.mp4', '.avi', '.mov',
    '.zip', '.rar', '.7z', '.tar', '.gz'
}

ALLOWED_MIME_TYPES = {
    'text/plain', 'application/pdf',
    'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.ms-powerpoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/svg+xml',
    'audio/mpeg', 'audio/wav', 'video/mp4', 'video/x-msvideo', 'video/quicktime',
    'application/zip', 'application/x-rar-compressed', 'application/x-7z-compressed',
    'application/x-tar', 'application/gzip'
}


def validate_file(file: UploadFile) -> None:
    """
    Validate uploaded file.
    
    Args:
        file: Uploaded file
        
    Raises:
        HTTPException: If file validation fails
    """
    # Check file size
    if file.size and file.size > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE} bytes"
        )
    
    # Check file extension
    file_extension = Path(file.filename).suffix.lower() if file.filename else ''
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{file_extension}' is not allowed"
        )
    
    # Check MIME type
    if file.content_type and file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"MIME type '{file.content_type}' is not allowed"
        )


async def save_file(file: UploadFile, file_id: UUID) -> str:
    """
    Save uploaded file to disk.
    
    Args:
        file: Uploaded file
        file_id: Unique file identifier
        
    Returns:
        File path where the file was saved
        
    Raises:
        HTTPException: If file saving fails
    """
    try:
        # Create upload directory if it doesn't exist
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        file_extension = Path(file.filename).suffix if file.filename else ''
        filename = f"{file_id}{file_extension}"
        file_path = upload_dir / filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return str(file_path)
        
    except Exception as e:
        logger.error(f"File saving error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save file"
        )


@router.post("/upload", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    is_public: bool = Form(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ResourceResponse:
    """
    Upload a file and create a resource record.
    
    Args:
        file: File to upload
        name: Optional custom name for the resource
        description: Optional description
        is_public: Whether the file should be publicly accessible
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Created resource information
        
    Raises:
        HTTPException: If upload fails
    """
    try:
        # Validate file
        validate_file(file)
        
        # Create resource record first
        resource_service = ResourceService(db)
        
        from app.schemas.resource import ResourceCreate
        resource_data = ResourceCreate(
            name=name or file.filename or "Uploaded File",
            description=description or f"Uploaded file: {file.filename}",
            resource_type="file",
            is_public=is_public,
            metadata={
                "original_filename": file.filename,
                "content_type": file.content_type,
                "file_size": file.size
            }
        )
        
        resource = await resource_service.create(resource_data, current_user.id)
        
        # Save file to disk
        file_path = await save_file(file, resource.id)
        
        # Update resource with file information
        from app.schemas.resource import ResourceUpdate
        update_data = ResourceUpdate(
            metadata={
                **resource.metadata,
                "file_path": file_path,
                "file_size": file.size
            }
        )
        
        resource = await resource_service.update(resource.id, update_data)
        
        logger.info(f"File uploaded: {file.filename} by {current_user.username}")
        
        return ResourceResponse.from_orm(resource)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during file upload"
        )


@router.get("/{file_id}/download")
async def download_file(
    file_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> FileResponse:
    """
    Download a file by resource ID.
    
    Args:
        file_id: Resource ID of the file
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        File response for download
        
    Raises:
        HTTPException: If file not found or access denied
    """
    try:
        resource_service = ResourceService(db)
        resource = await resource_service.get(file_id)
        
        if not resource:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        if resource.resource_type != "file":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resource is not a file"
            )
        
        # Check access permissions
        if not resource.is_public and resource.created_by != current_user.id:
            # Check if user has admin permissions
            if current_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this file"
                )
        
        # Get file path from metadata
        file_path = resource.metadata.get("file_path")
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found on disk"
            )
        
        # Get original filename and content type
        original_filename = resource.metadata.get("original_filename", resource.name)
        content_type = resource.metadata.get("content_type", "application/octet-stream")
        
        logger.info(f"File downloaded: {original_filename} by {current_user.username}")
        
        return FileResponse(
            path=file_path,
            filename=original_filename,
            media_type=content_type
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File download error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during file download"
        )


@router.get("/{file_id}/info", response_model=ResourceResponse)
async def get_file_info(
    file_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ResourceResponse:
    """
    Get file information by resource ID.
    
    Args:
        file_id: Resource ID of the file
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        File resource information
        
    Raises:
        HTTPException: If file not found or access denied
    """
    try:
        resource_service = ResourceService(db)
        resource = await resource_service.get(file_id)
        
        if not resource:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        if resource.resource_type != "file":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resource is not a file"
            )
        
        # Check access permissions
        if not resource.is_public and resource.created_by != current_user.id:
            # Check if user has admin permissions
            if current_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this file"
                )
        
        return ResourceResponse.from_orm(resource)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File info retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during file info retrieval"
        )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Delete a file and its resource record.
    
    Args:
        file_id: Resource ID of the file
        db: Database session
        current_user: Current authenticated user
        
    Raises:
        HTTPException: If file not found or access denied
    """
    try:
        resource_service = ResourceService(db)
        resource = await resource_service.get(file_id)
        
        if not resource:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        if resource.resource_type != "file":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resource is not a file"
            )
        
        # Check ownership or admin permissions
        if resource.created_by != current_user.id:
            if current_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to delete this file"
                )
        
        # Delete file from disk
        file_path = resource.metadata.get("file_path")
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"File deleted from disk: {file_path}")
            except Exception as e:
                logger.warning(f"Failed to delete file from disk: {str(e)}")
        
        # Delete resource record
        await resource_service.delete(file_id)
        
        logger.info(f"File deleted: {resource.name} by {current_user.username}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during file deletion"
        )