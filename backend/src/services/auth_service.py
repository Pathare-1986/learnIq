from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from src.core.exceptions import DuplicateEmailException, InvalidCredentialsException
from src.core.jwt_handler import create_access_token
from src.db.mongo import MongoDB
from src.models.user import AccessTokenResponse, UserLoginRequest, UserPublic, UserRegisterRequest
from src.utils.password import hash_password, verify_password


class AuthService:
    def __init__(self) -> None:
        self.users = MongoDB.users_collection()

    async def register_user(self, payload: UserRegisterRequest) -> UserPublic:
        normalized_email = payload.email.lower().strip()

        user_doc = {
            "full_name": payload.full_name.strip(),
            "email": normalized_email,
            "hashed_password": hash_password(payload.password),
            "created_at": datetime.now(tz=timezone.utc),
        }

        try:
            result = await self.users.insert_one(user_doc)
        except DuplicateKeyError as exc:
            raise DuplicateEmailException() from exc

        return UserPublic(
            id=str(result.inserted_id),
            full_name=user_doc["full_name"],
            email=user_doc["email"],
            created_at=user_doc["created_at"],
        )

    async def login_user(self, payload: UserLoginRequest) -> AccessTokenResponse:
        normalized_email = payload.email.lower().strip()
        user = await self.users.find_one({"email": normalized_email})

        if user is None:
            raise InvalidCredentialsException()

        if not verify_password(payload.password, user["hashed_password"]):
            raise InvalidCredentialsException()

        token = create_access_token(user_id=str(user["_id"]), email=user["email"])
        return AccessTokenResponse(access_token=token)

    async def get_user_by_id(self, user_id: str):
        if not ObjectId.is_valid(user_id):
            return None

        user = await self.users.find_one({"_id": ObjectId(user_id)})
        if user is None:
            return None

        return UserPublic(
            id=str(user["_id"]),
            full_name=user["full_name"],
            email=user["email"],
            created_at=user.get("created_at"),
        )


def get_auth_service() -> AuthService:
    return AuthService()
