from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.config import settings
from app.database import migrate_schema, get_db
from app.models import User, Trade
from app.schemas import TradeIn, UserOut
from app.dependencies import current_user, subscribed_user, owner_user
from app.billing import router as billing_router
from pathlib import Path
from urllib.parse import urlparse
from fastapi.responses import HTMLResponse

app = FastAPI(
    title=settings.app_name, version="0.3.0",
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None if settings.environment == "production" else "/redoc",
    openapi_url=None if settings.environment == "production" else "/openapi.json",
)

@app.on_event("startup")
def startup():
    migrate_schema()

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    parsed_auth = urlparse(settings.neon_auth_base_url)
    auth_origin = f"{parsed_auth.scheme}://{parsed_auth.netloc}" if parsed_auth.scheme and parsed_auth.netloc else ""
    response.headers["Content-Security-Policy"] = f"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' {auth_origin}; base-uri 'self'; frame-ancestors 'none'; object-src 'none'; form-action 'self'; upgrade-insecure-requests"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(billing_router)

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "demo-only", "auth": "neon-managed"}

@app.get("/api/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

@app.get("/api/markets")
def markets(user: User = Depends(subscribed_user)):
    return {"data_type":"illustrative_demo_data","markets":[
        {"symbol":"BTC/USD","change":"+1.8%","activity":"High","signal":"WAIT"},
        {"symbol":"EUR/USD","change":"-0.3%","activity":"High","signal":"WAIT"},
        {"symbol":"XAU/USD","change":"+0.6%","activity":"Medium","signal":"WAIT"},
        {"symbol":"S&P 500","change":"+0.2%","activity":"Medium","signal":"WAIT"}]}

@app.get("/api/portfolio")
def portfolio(user: User = Depends(subscribed_user), db: Session = Depends(get_db)):
    trades = db.scalars(select(Trade).where(Trade.user_id == user.id).order_by(Trade.created_at.desc())).all()
    return {"mode": "demo", "virtual_balance": 10000.00, "trade_count": len(trades)}

@app.get("/api/trades")
def list_trades(user: User = Depends(subscribed_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Trade).where(Trade.user_id == user.id).order_by(Trade.created_at.desc())).all()
    return [{"id":t.id,"symbol":t.symbol,"side":t.side,"quantity":float(t.quantity),"mode":t.mode,"status":t.status,"created_at":t.created_at.isoformat()} for t in rows]

@app.post("/api/trades")
def create_trade(data: TradeIn, user: User = Depends(subscribed_user), db: Session = Depends(get_db)):
    if data.side.upper() not in {"BUY","SELL"}:
        raise HTTPException(422, "Side must be BUY or SELL")
    trade = Trade(user_id=user.id, symbol=data.symbol.upper(), side=data.side.upper(), quantity=data.quantity, mode="demo", status="simulated", note="Demo ledger only; no broker order placed.")
    db.add(trade); db.commit(); db.refresh(trade)
    return {"id":trade.id,"status":"simulated","mode":"demo","message":"Demo trade recorded. No real order was sent."}

@app.get("/api/admin/overview")
def admin_overview(owner: User = Depends(owner_user), db: Session = Depends(get_db)):
    return {
        "total_users": db.query(func.count(User.id)).scalar() or 0,
        "active_users": db.query(func.count(User.id)).filter(User.is_active == True).scalar() or 0,
        "paid_subscriptions": db.query(func.count(User.id)).filter(User.subscription_status.in_(["active", "trialing"])).scalar() or 0,
        "demo_trades": db.query(func.count(Trade.id)).scalar() or 0,
    }

@app.get("/api/admin/users")
def admin_users(owner: User = Depends(owner_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).order_by(User.created_at.desc()).limit(500)).all()
    return [{"id":u.id,"email":u.email,"role":u.role,"is_active":u.is_active,"subscription_status":u.subscription_status,"created_at":u.created_at.isoformat() if u.created_at else None} for u in rows]

@app.post("/api/admin/users/{user_id}/suspend")
def suspend_user(user_id: int, owner: User = Depends(owner_user), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target: raise HTTPException(404, "User not found")
    if target.role == "owner": raise HTTPException(403, "Owner accounts cannot be suspended from this endpoint")
    target.is_active = False; db.commit()
    return {"status":"suspended","user_id":target.id}

@app.post("/api/admin/users/{user_id}/restore")
def restore_user(user_id: int, owner: User = Depends(owner_user), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target: raise HTTPException(404, "User not found")
    target.is_active = True; db.commit()
    return {"status":"active","user_id":target.id}

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "static" / "website.html")

@app.get("/app")
def trading_app():
    page = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    page = page.replace("NEON_AUTH_URL_PLACEHOLDER", settings.neon_auth_base_url)
    return HTMLResponse(page)

app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
