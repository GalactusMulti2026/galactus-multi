import os
from urllib.parse import urlparse

class Settings:
    app_name = os.getenv("APP_NAME", "GALACTUS MULTI")
    environment = os.getenv("ENVIRONMENT", "development").lower()
    secret_key = os.getenv("SECRET_KEY", "")
    database_url = os.getenv("DATABASE_URL", "sqlite:///./galactus.db")
    access_token_minutes = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8000").rstrip("/")
    currency = os.getenv("SUBSCRIPTION_CURRENCY", "USD")
    display_price = os.getenv("SUBSCRIPTION_DISPLAY_PRICE", "9.99")
    stripe_secret_key = os.getenv("STRIPE_SECRET_KEY", "")
    stripe_webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
    stripe_price_id = os.getenv("STRIPE_PRICE_ID", "")

settings = Settings()
if settings.environment == "production":
    if len(settings.secret_key) < 32 or settings.secret_key.lower() in {"change-me", "secret", "dev"}:
        raise RuntimeError("Production requires a randomly generated SECRET_KEY of at least 32 characters.")
    parsed = urlparse(settings.frontend_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise RuntimeError("Production FRONTEND_URL must be a valid HTTPS origin.")
    if settings.database_url.startswith("sqlite"):
        raise RuntimeError("Production must use PostgreSQL or another managed production database.")
