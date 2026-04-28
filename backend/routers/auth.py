from fastapi import APIRouter, HTTPException, status, Request
from backend.models.user import (
    TenantRegister, LoginRequest, RefreshTokenRequest,
    ForgotPasswordRequest, ResetPasswordRequest,
    UpdateProfileRequest, ChangePasswordRequest,
)
from backend.services.auth_service import AuthService
from backend.services.email_service import email_service
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response, error_response
from backend.database import get_database
from backend.middleware.rate_limit_middleware import limiter
from fastapi import Depends
from bson import ObjectId

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register")
async def register(data: TenantRegister):
    tenant = await AuthService.register_tenant(data.model_dump())
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    tokens = AuthService.create_tokens(tenant)
    tenant_resp = AuthService.format_tenant_response(tenant)

    # Send welcome email (non-blocking)
    try:
        await email_service.send_welcome_email(tenant["email"], tenant["business_name"])
    except Exception:
        pass

    return success_response(
        data={"tenant": tenant_resp, **tokens},
        message="Registration successful",
    )


@router.post("/login")
@limiter.limit("5/15minutes")
async def login(request: Request, data: LoginRequest):
    user = await AuthService.authenticate_tenant(data.email, data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.get("status") == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account suspended. Contact support.",
        )

    tokens = AuthService.create_tokens(user)
    user_resp = AuthService.format_tenant_response(user)

    return success_response(
        data={"tenant": user_resp, **tokens},
        message="Login successful",
    )


@router.post("/refresh")
async def refresh_token(data: RefreshTokenRequest):
    payload = AuthService.verify_token(data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    new_token = AuthService.create_access_token({
        "sub": payload["sub"],
        "email": payload["email"],
        "role": payload["role"],
        "plan": payload.get("plan", "none"),
    })

    return success_response(data={"access_token": new_token})


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_tenant)):
    return success_response(message="Logged out successfully")


@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest):
    db = get_database()
    tenant = await db.tenants.find_one({"email": data.email})
    if tenant:
        import uuid
        reset_token = uuid.uuid4().hex
        from backend.utils.helpers import utc_now
        from datetime import timedelta
        await db.tenants.update_one(
            {"_id": tenant["_id"]},
            {"$set": {
                "reset_token": reset_token,
                "reset_token_expires": utc_now() + timedelta(hours=1),
            }},
        )
        try:
            await email_service.send_password_reset_email(data.email, reset_token)
        except Exception:
            pass

    return success_response(message="If the email exists, a reset link has been sent")


@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest):
    db = get_database()
    from backend.utils.helpers import utc_now
    tenant = await db.tenants.find_one({
        "reset_token": data.token,
        "reset_token_expires": {"$gt": utc_now()},
    })
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    new_hash = AuthService.hash_password(data.new_password)
    await db.tenants.update_one(
        {"_id": tenant["_id"]},
        {"$set": {"password_hash": new_hash},
         "$unset": {"reset_token": "", "reset_token_expires": ""}},
    )

    return success_response(message="Password reset successfully")


@router.get("/me")
async def get_profile(current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    tenant = await db.tenants.find_one({"_id": ObjectId(current_user["sub"])})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return success_response(data=AuthService.format_tenant_response(tenant))


@router.put("/me")
async def update_profile(data: UpdateProfileRequest,
                         current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    from backend.utils.helpers import utc_now
    update_data["updated_at"] = utc_now()

    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": update_data},
    )

    tenant = await db.tenants.find_one({"_id": ObjectId(current_user["sub"])})
    return success_response(data=AuthService.format_tenant_response(tenant))


@router.post("/change-password")
async def change_password(data: ChangePasswordRequest,
                          current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    tenant = await db.tenants.find_one({"_id": ObjectId(current_user["sub"])})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if not AuthService.verify_password(data.current_password, tenant["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    new_hash = AuthService.hash_password(data.new_password)
    await db.tenants.update_one(
        {"_id": tenant["_id"]},
        {"$set": {"password_hash": new_hash}},
    )

    return success_response(message="Password changed successfully")
