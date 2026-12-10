"""Authentication service for JWT and Basic Auth token management"""
import os
import base64
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

# Suppress bcrypt version warnings from passlib
logging.getLogger("passlib").setLevel(logging.ERROR)

from passlib.context import CryptContext

logger = logging.getLogger(__name__)
from jose import JWTError, jwt
from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, HTTPBasic, HTTPBasicCredentials

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Security schemes
security_bearer = HTTPBearer()
security_basic = HTTPBasic()



# Basic Auth configuration
USER_AUTH = os.getenv("USER_AUTH")
PASS_AUTH = os.getenv("PASS_AUTH")

invalid_pass_exception = HTTPException(
                status_code=401,
                detail="Invalid username or password",
                headers={"WWW-Authenticate": "Basic"},
            )

invalid_jwt_exception = HTTPException(status_code=401, detail="Invalid JWT token")

def authenticate_user(username: str, password: str):
    """Authenticate a user using environment variables"""
    logger.info(f"Authenticating user: {username}")
    
    if not USER_AUTH or not PASS_AUTH:
        logger.error("Basic Auth environment variables not set")
        return False

    if username == USER_AUTH and password == PASS_AUTH:
        logger.info(f"User {username} authenticated successfully via Basic Auth")
        return {
            "id": "env-user",
            "username": username,
            "email": "user@pegadaian.co.id",
            "name": "Data User",
            "disabled": False,
        }
    
    logger.warning(f"Authentication failed for user: {username}")
    return False





class AuthService:
    """Authentication service for JWT and Basic Auth operations"""

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def get_password_hash(password: str) -> str:
        """Hash a password"""
        return pwd_context.hash(password)

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
        """Create JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    @staticmethod
    def verify_token(token: str) -> dict:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid token")

    @staticmethod
    def verify_basic_auth(credentials: HTTPBasicCredentials) -> dict:
        """Verify Basic Auth credentials"""
        user = authenticate_user(credentials.username, credentials.password)
        if not user:
            raise invalid_pass_exception
        return user

    @staticmethod
    def _build_jwt_user(payload: dict) -> dict:
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        return {
            "id": user_id,
            "username": payload.get("username"),
            "email": payload.get("email"),
            "name": payload.get("name"),
            "auth_type": "jwt"
        }

    @staticmethod
    def _decode_basic_auth_header(auth_header: str) -> HTTPBasicCredentials:
        encoded_credentials = auth_header[6:]  # Remove "Basic " prefix
        decoded_credentials = base64.b64decode(encoded_credentials).decode('utf-8')
        username, password = decoded_credentials.split(':', 1)
        return HTTPBasicCredentials(username=username, password=password)

    @staticmethod
    def get_current_user(
        request: Request,
        bearer_credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
        basic_credentials: Optional[HTTPBasicCredentials] = Depends(security_basic)
    ) -> dict:
        """
        Get current authenticated user from either JWT token or Basic Auth.
        Prioritizes JWT if both are provided.
        """
        auth_header = request.headers.get("authorization", "")

        if auth_header.startswith("Bearer "):
            try:
                if bearer_credentials is None:
                    raise HTTPException(status_code=401, detail="Invalid JWT token format")

                payload = AuthService.verify_token(bearer_credentials.credentials)
                return AuthService._build_jwt_user(payload)
            except HTTPException:
                raise
            except Exception:
                raise invalid_jwt_exception

        if auth_header.startswith("Basic "):
            try:
                if basic_credentials is None:
                    raise HTTPException(
                        status_code=401,
                        detail="Invalid Basic Auth format",
                        headers={"WWW-Authenticate": "Basic"},
                    )

                user = AuthService.verify_basic_auth(basic_credentials)
                user["auth_type"] = "basic"
                return user
            except HTTPException:
                raise
            except Exception:
                raise invalid_pass_exception

        raise HTTPException(
            status_code=401,
            detail="Authentication required. Use Bearer token or Basic Auth.",
            headers={"WWW-Authenticate": "Bearer, Basic"},
        )

    @staticmethod
    def get_current_user_basic_auth(basic_credentials: HTTPBasicCredentials = Depends(security_basic)) -> dict:
        """
        Get current user from Basic Auth only.
        Used specifically for login endpoint.
        """
        logger.info(f"Basic auth credentials received: username={basic_credentials.username}")
        return AuthService.verify_basic_auth(basic_credentials)

    @staticmethod
    def get_current_user_optional(request: Request) -> Optional[dict]:
        """
        Get current user if authenticated, otherwise return None.
        Used for endpoints that work with or without authentication.
        """
        try:
            return AuthService.get_current_user(request)
        except HTTPException:
            return None


async def get_current_user_dependency(request: Request) -> dict:
    """
    FastAPI dependency function for authentication.
    Manually parses Authorization header.
    """
    auth_header = request.headers.get("authorization", "")

    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        try:
            payload = AuthService.verify_token(token)
            return AuthService._build_jwt_user(payload)
        except Exception:
            raise invalid_jwt_exception

    if auth_header.startswith("Basic "):
        try:
            basic_credentials = AuthService._decode_basic_auth_header(auth_header)
            user = AuthService.verify_basic_auth(basic_credentials)
            user["auth_type"] = "basic"
            return user
        except Exception:
            raise invalid_pass_exception

    raise HTTPException(
        status_code=401,
        detail="Authentication required. Use Bearer token or Basic Auth.",
        headers={"WWW-Authenticate": "Bearer, Basic"},
    )
