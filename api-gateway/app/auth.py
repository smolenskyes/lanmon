from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from app.config import settings
import logging

logger = logging.getLogger(__name__)

security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Verify JWT token and return payload
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
            
        return payload
        
    except JWTError as e:
        logger.error(f"JWT validation error: {str(e)}")
        raise credentials_exception

def create_token(data: dict, expires_delta: int = None) -> str:
    """
    Create JWT token
    """
    to_encode = data.copy()
    
    if expires_delta:
        from datetime import datetime, timedelta
        expire = datetime.utcnow() + timedelta(seconds=expires_delta)
    else:
        from datetime import datetime, timedelta
        expire = datetime.utcnow() + timedelta(seconds=settings.JWT_EXPIRATION)
        
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

# Optional: Role-based access control
async def require_admin(user: dict = Depends(verify_token)) -> dict:
    """
    Require admin privileges
    """
    if not user.get("is_superuser", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    return user

async def require_user(user: dict = Depends(verify_token)) -> dict:
    """
    Require any authenticated user
    """
    return user