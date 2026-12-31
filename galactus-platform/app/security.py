from jwt import PyJWKClient, decode as jwt_decode, InvalidTokenError
from app.config import settings

_jwks_client = PyJWKClient(settings.neon_auth_jwks_url, cache_keys=True, lifespan=3600)

def verify_neon_access_token(token: str) -> dict:
    """Verify a Neon Managed Better Auth EdDSA session JWT."""
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        claims = jwt_decode(
            token,
            signing_key.key,
            algorithms=["EdDSA"],
            issuer=settings.neon_auth_issuer,
            options={"require": ["exp", "iat", "sub", "iss"]},
        )
        if not isinstance(claims.get("sub"), str) or not claims["sub"]:
            raise InvalidTokenError("Missing subject")
        if not isinstance(claims.get("email"), str) or not claims["email"]:
            raise InvalidTokenError("Missing email")
        return claims
    except Exception as exc:
        raise ValueError("Invalid or expired Neon Auth session") from exc
