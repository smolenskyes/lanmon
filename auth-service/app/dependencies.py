from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_current_user, require_admin
from app.models import User

def get_db_session():
    """Dependency to get database session"""
    return Depends(get_db)

def get_current_user_dependency():
    """Dependency to get current user"""
    return Depends(get_current_user)

def get_admin_user_dependency():
    """Dependency to get admin user"""
    return Depends(require_admin)