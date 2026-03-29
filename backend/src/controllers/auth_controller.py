from src.models.user import AccessTokenResponse, MessageResponse, UserLoginRequest, UserPublic, UserRegisterRequest
from src.services.auth_service import AuthService


async def register_controller(
    payload: UserRegisterRequest,
    auth_service: AuthService,
) -> UserPublic:
    return await auth_service.register_user(payload)


async def login_controller(
    payload: UserLoginRequest,
    auth_service: AuthService,
) -> AccessTokenResponse:
    return await auth_service.login_user(payload)


async def protected_health_controller(current_user: UserPublic) -> MessageResponse:
    return MessageResponse(message=f"Authenticated as {current_user.email}")
