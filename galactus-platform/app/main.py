from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.config import settings
from app.database import Base, engine, get_db
from app.models import User, Trade
from app.schemas import RegisterIn, LoginIn, TradeIn, UserOut
from app.security import hash_password, verify_password, create_access_token
from app.dependencies import current_user, subscribed_user, owner_user
from app.billing import router as billing_router
from pathlib import Path\nfrom collections import defaultdict, deque\nfrom time import monotonic\nfrom threading import Lock
from pathlib import Path
from collections import defaultdict, deque
from time import monotonic
from threading import Lock
Base.metadata.create_all(bind=engine)
app = FastAPI(
    title=settings.app_name, version="0.2.0",
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None if settings.environment == "production" else "/redoc",
    openapi_url=None if settings.environment == "production" else "/openapi.json",
)

# Basic per-process throttling. For multi-instance production, replace with a
# shared Redis-backed limiter at the edge/API gateway.
_rate_buckets = defaultdict(deque)
_rate_lock = Lock()

@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    path = request.url.path
    if path in {"/api/auth/login", "/api/auth/register"}:
        client_ip = request.client.host if request.client else "unknown"
        now = monotonic()
        key = (client_ip, path)
        with _rate_lock:
            bucket = _rate_buckets[key]
            while bucket and now - bucket[0] > 60:
                bucket.popleft()
            if len(bucket) >= (8 if path.endswith("login") else 5):
                from fastapi.responses import JSONResponse
                return JSONResponse({"detail": "Too many attempts. Try again later."}, status_code=429,
                                    headers={"Retry-After": "60"})
            bucket.append(now)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; base-uri 'self'; frame-ancestors 'none'; object-src 'none'; form-action 'self'; upgrade-insecure-requests"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url], allow_credentials=True, allow_methods=["GET","POST"], allow_headers=["Authorization","Content-Type"])
app.include_router(billing_router)

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "demo-only"}

@app.post("/api/auth/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "An account with this email already exists")
    user = User(email=email, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "subscription_status": user.subscription_status}

@app.post("/api/auth/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "subscription_status": user.subscription_status}

@app.get("/api/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

@app.get("/api/markets")
def markets(user: User = Depends(subscribed_user)):
    # Clearly illustrative values until licensed live market-data adapters are installed.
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
    return [{
        "id": u.id, "email": u.email, "role": u.role,
        "is_active": u.is_active, "subscription_status": u.subscription_status,
        "created_at": u.created_at.isoformat() if u.created_at else None
    } for u in rows]

@app.post("/api/admin/users/{user_id}/suspend")
def suspend_user(user_id: int, owner: User = Depends(owner_user), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found")
    if target.role == "owner":
        raise HTTPException(403, "Owner accounts cannot be suspended from this endpoint")
    target.is_active = False
    db.commit()
    return {"status": "suspended", "user_id": target.id}

@app.post("/api/admin/users/{user_id}/restore")
def restore_user(user_id: int, owner: User = Depends(owner_user), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found")
    target.is_active = True
    db.commit()
    return {"status": "active", "user_id": target.id}


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "static" / "website.html")

@app.get("/app")
def trading_app():
    return FileResponse(Path(__file__).parent / "static" / "index.html")

app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
