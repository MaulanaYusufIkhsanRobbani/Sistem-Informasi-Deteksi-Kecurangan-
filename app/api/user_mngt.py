"""User Management API endpoints"""
import logging
from fastapi import APIRouter, HTTPException, Depends, Path, Body

from ..models import (
    UserMngt,
    UserUpdateRequest,
    UserResponse,
    UserResponseData,
    UserListResponse,
    UserListData,
    APIResponse
)
from ..services.pg_service import PostgreSQLService
from ..services.auth_service import get_current_user_dependency

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/user-management", tags=["user-management"])

# Initialize PostgreSQL service
pg_service = PostgreSQLService()


@router.get("/role/{nik}", response_model=UserResponse)
async def get_role(
    nik: str = Path(..., description="NIK (Nomor Induk Karyawan) to get role"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Get user role information by NIK

    - **nik**: NIK of the user to retrieve
    - Returns user information including role details
    """
    try:
        user = pg_service.get_user_by_nik(nik)
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"User with NIK {nik} not found"
            )

        return UserResponse(
            responseCode="2005312104",
            responseDesc="Successfully retrieved user details",
            data=UserResponseData(user=user)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user role for NIK: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while retrieving user role"
        )


@router.put("/user/{nik}", response_model=UserResponse)
async def update_user(
    nik: str = Path(..., description="NIK (Nomor Induk Karyawan) to update user"),
    update_data: UserUpdateRequest = Body(..., description="User data to update"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Update user information by NIK

    - **nik**: NIK of the user to update
    - **update_data**: Fields to update (nama, role_code, description, unit_kerja)
    - Returns updated user information
    """
    try:
        # Check if user exists
        existing_user = pg_service.get_user_by_nik(nik)
        if not existing_user:
            raise HTTPException(
                status_code=404,
                detail=f"User with NIK {nik} not found"
            )

        # Update user
        success = pg_service.update_user(nik, update_data)
        if not success:
            raise HTTPException(
                status_code=400,
                detail="No fields were updated"
            )

        # Get updated user data
        updated_user = pg_service.get_user_by_nik(nik)

        return UserResponse(
            responseCode="2005312204",
            responseDesc="Successfully updated user details",
            data=UserResponseData(user=updated_user)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while updating user"
        )


@router.post("/user", response_model=UserResponse)
async def create_user(
    user: UserMngt = Body(..., description="User data to create"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Create new user

    - **user**: User data including NIK, nama, role_code, description, unit_kerja
    - Returns created user information
    """
    try:
        # Check if user already exists
        existing_user = pg_service.get_user_by_nik(user.nik)
        if existing_user:
            raise HTTPException(
                status_code=409,
                detail=f"User with NIK {user.nik} already exists"
            )

        # Create user
        success = pg_service.create_user(user)
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to create user"
            )

        return UserResponse(
            responseCode="2005312304",
            responseDesc="Successfully created user",
            data=UserResponseData(user=user)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user {user.nik}: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while creating user"
        )


@router.delete("/user/{nik}", response_model=APIResponse)
async def delete_user(
    nik: str = Path(..., description="NIK (Nomor Induk Karyawan) to delete user"),
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Delete user by NIK

    - **nik**: NIK of the user to delete
    - Returns success message
    """
    try:
        # Check if user exists
        existing_user = pg_service.get_user_by_nik(nik)
        if not existing_user:
            raise HTTPException(
                status_code=404,
                detail=f"User with NIK {nik} not found"
            )

        # Delete user
        success = pg_service.delete_user(nik)
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to delete user"
            )

        return APIResponse(
            responseCode="2005312404",
            responseDesc=f"User with NIK {nik} deleted successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while deleting user"
        )


@router.get("/users", response_model=UserListResponse)
async def get_all_users(
    current_user: dict = Depends(get_current_user_dependency)
):
    """
    Get all users

    - Returns list of all users with their information
    """
    try:
        users = pg_service.get_all_users()

        return UserListResponse(
            responseCode="2005312504",
            responseDesc="Successfully retrieved user list",
            data=UserListData(users=users, total_count=len(users))
        )
    except Exception as e:
        logger.error(f"Error retrieving all users: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error while retrieving users"
        )


