from pydantic import BaseModel, EmailStr, UUID4, field_validator, model_validator, Field
from typing import Dict, List, Optional
from datetime import datetime
import uuid
import re


class Users(BaseModel):
    id: Optional[UUID4] = Field(default_factory=uuid.uuid4)
    first_name: str
    last_name: str
    username: Optional[str] = Field(None , min_length=3, max_length=25, description="username must be 3-25 characters")
    email: EmailStr
    hashed_password: str
    disabled: Optional[bool] = Field(default=False)



    model_config = {
        "from_attributes": True  # ✅ allow constructing from SQLAlchemy objects
    }

    @model_validator(mode="after")
    def auto_complete(cls, model) -> None:
        if not model.username:
            model.username = f"{model.first_name} {model.last_name}"
        return model



class SignUp(BaseModel):
    first_name: str = Field(..., min_length=3, max_length=25, description="First name must be 3–25 characters long")
    last_name: str = Field(..., min_length=3, max_length=25, description="Last name must be 3–25 characters long")
    username: Optional[str] = Field(None, min_length=3, max_length=25, description="Username must be 3–25 characters long (optional)")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=8, max_length=100, description="Password must be at least 8 characters long")
    age: int = Field(..., ge=7, le=80, description="Age must be between 7 and 80")
    phone: str = Field(..., min_length=7, max_length=15, description="Phone number must be 7–15 digits")
    nationality: str = Field(..., min_length=2, max_length=56, description="Nationality must be 2–56 characters")
    state: str = Field(..., min_length=2, max_length=56, description="State must be 2–56 characters")



    model_config = {
        "from_attributes": True  # ✅ allow constructing from SQLAlchemy objects
    }
    
    @field_validator('password')
    def validate_password(cls, v):
        errors = []
        if len(v) < 8:
            errors.append("at least 8 characters")
        if not re.search(r'[A-Z]', v):
            errors.append("one uppercase letter")
        if not re.search(r'[a-z]', v):
            errors.append("one lowercase letter")
        if not re.search(r'\d', v):
            errors.append("one number")
        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:"\\|,.<>?]', v):
            errors.append("one special character")
        if errors:
            raise ValueError(f"Password must contain: {', '.join(errors)}")
        return v
    
    @field_validator('first_name', 'last_name')
    def validate_names(cls, v):
        if not re.match(r'^[a-zA-Z\s]+$', v):
            raise ValueError('Names can only contain letters and spaces')
        return v.title()
    
    @model_validator(mode="after")
    def auto_complete(cls, model) -> None:
        if not model.username:
            model.username = f"{model.first_name} {model.last_name}"
        return model


class TokenResponse(BaseModel):
    """Schema for token response"""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer')")
    expires_in: int = Field(..., description="Token expiration time in seconds")
    message: Optional[str] = Field(None, description="Success message")


class Login(BaseModel):
    username: str = Field(..., description="could be user name or email")
    password: str = Field(..., description="user password")

class ChangePassword(BaseModel):
    user_id: UUID4
    old_password: str
    new_password: str

    @field_validator('new_password')
    def validate_password(cls, v):
        errors = []
        if len(v) < 8:
            errors.append("at least 8 characters")
        if not re.search(r'[A-Z]', v):
            errors.append("one uppercase letter")
        if not re.search(r'[a-z]', v):
            errors.append("one lowercase letter")
        if not re.search(r'\d', v):
            errors.append("one number")
        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:"\\|,.<>?]', v):
            errors.append("one special character")
        if errors:
            raise ValueError(f"Password must contain: {', '.join(errors)}")
        return v

