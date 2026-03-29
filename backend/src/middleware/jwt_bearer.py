from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.exceptions import InvalidTokenException, MissingTokenException
from src.core.jwt_handler import decode_access_token
from src.services.auth_service import AuthService, get_auth_service


security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    auth_service: AuthService = Depends(get_auth_service),
):
    if credentials is None:
        raise MissingTokenException()

    if credentials.scheme.lower() != "bearer":
        raise InvalidTokenException()

    payload = decode_access_token(credentials.credentials)

    user_id = payload.get("sub")
    email = payload.get("email")

    if not user_id or not email:
        raise InvalidTokenException()

    user = await auth_service.get_user_by_id(user_id)
    if user is None or user.email != email:
        raise InvalidTokenException()

    return user
