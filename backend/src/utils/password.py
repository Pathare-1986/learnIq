import bcrypt


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))


def validate_password_strength(password: str) -> list[str]:
    errors: list[str] = []

    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    if not any(ch.isalpha() for ch in password):
        errors.append("Password must contain at least one letter")
    if not any(ch.isdigit() for ch in password):
        errors.append("Password must contain at least one number")

    return errors
