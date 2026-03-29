from fastapi import APIRouter, Depends, status

from src.controllers.auth_controller import login_controller, protected_health_controller, register_controller
from src.middleware.jwt_bearer import get_current_user
from src.models.user import AccessTokenResponse, MessageResponse, UserLoginRequest, UserPublic, UserRegisterRequest
from src.services.auth_service import AuthService, get_auth_service

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await register_controller(payload, auth_service)


@router.post("/login", response_model=AccessTokenResponse, status_code=status.HTTP_200_OK)
async def login(
    payload: UserLoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await login_controller(payload, auth_service)


@router.get("/me", response_model=UserPublic, status_code=status.HTTP_200_OK)
async def me(current_user: UserPublic = Depends(get_current_user)):
    return current_user


@router.get("/protected", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def protected(current_user: UserPublic = Depends(get_current_user)):
    return await protected_health_controller(current_user)
