from datetime import datetime, timedelta, timezone
from jose import jwt as legacy_jwt, JWTError
from passlib.context import CryptContext
from jwt import PyJWKClient, decode as jwt_decode, InvalidTokenError
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_jwks_client = PyJWKClient(settings.neon_auth_jwks_url, cache_keys=True, lifespan=3600)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)

def verify_neon_access_token(token: str) -> dict:
    """Verify a Neon Managed Better Auth EdDSA session JWT."""
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        claims = jwt_decode(
            token,
            signing_key.key,
            algorithms=["EdDSA"],
            issuer=settings.neon_auth_issuer,
            audience=settings.neon_auth_issuer,
            options={"require": ["exp", "iat", "sub"]},
        )
        if not isinstance(claims.get("sub"), str) or not claims.get("sub"):
            raise InvalidTokenError("Missing subject")
        if not isinstance(claims.get("email"), str) or not claims.get("email"):
            raise InvalidTokenError("Missing email")
        return claims
    except Exception as exc:
        raise ValueError("Invalid or expired Neon Auth session") from exc
