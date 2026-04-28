from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


# --- Request Models ---

class TenantRegister(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=100)
    owner_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone: str = Field(..., pattern=r"^\+92[0-9]{10}$")
    city: str = Field(..., min_length=2, max_length=50)
    business_type: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class UpdateProfileRequest(BaseModel):
    business_name: Optional[str] = None
    owner_name: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    business_type: Optional[str] = None
    preferred_language: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


# --- Response Models ---

class TenantResponse(BaseModel):
    id: str
    business_name: str
    owner_name: str
    email: str
    phone: str
    city: str
    business_type: str
    preferred_language: str = "en"
    status: str
    role: str = "tenant"
    subscription: Optional[dict] = None
    credits: Optional[dict] = None
    created_at: Optional[str] = None


class AuthResponse(BaseModel):
    tenant: TenantResponse
    access_token: str
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
