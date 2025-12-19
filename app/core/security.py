from passlib.context import CryptContext


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    pass


def get_password_hash(password: str) -> str:
    """Generate password hash"""
    pass


def create_access_token(data: dict) -> str:
    """Create JWT access token"""
    pass


def verify_token(token: str) -> dict:
    """Verify and decode JWT token"""
    pass
