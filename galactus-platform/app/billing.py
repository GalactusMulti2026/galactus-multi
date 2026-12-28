import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.dependencies import current_user
from app.models import User

router = APIRouter(prefix="/api/billing", tags=["billing"])

@router.post("/checkout")
def create_checkout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not settings.stripe_secret_key or not settings.stripe_price_id:
        raise HTTPException(503, "Billing is not configured yet. Set Stripe keys and monthly price ID.")
    stripe.api_key = settings.stripe_secret_key
    customer_id = user.stripe_customer_id
    if not customer_id:
        customer = stripe.Customer.create(email=user.email, metadata={"galactus_user_id": str(user.id)})
        customer_id = customer.id
        user.stripe_customer_id = customer_id
        db.commit()
    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=customer_id,
        line_items=[{"price": settings.stripe_price_id, "quantity": 1}],
        success_url=settings.frontend_url + "/?billing=success",
        cancel_url=settings.frontend_url + "/?billing=cancelled",
        client_reference_id=str(user.id),
        metadata={"galactus_user_id": str(user.id)},
    )
    return {"checkout_url": session.url}

@router.post("/cancel")
def cancel_subscription(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not settings.stripe_secret_key or not user.stripe_subscription_id:
        raise HTTPException(400, "No active billing subscription is available to cancel.")
    stripe.api_key = settings.stripe_secret_key
    stripe.Subscription.modify(user.stripe_subscription_id, cancel_at_period_end=True)
    return {"message": "Cancellation requested for the end of the current billing period."}

@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    if not settings.stripe_secret_key or not settings.stripe_webhook_secret:
        raise HTTPException(503, "Stripe webhook is not configured.")
    stripe.api_key = settings.stripe_secret_key
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, signature, settings.stripe_webhook_secret)
    except Exception:
        raise HTTPException(400, "Invalid webhook signature or payload")
    obj = event["data"]["object"]
    if event["type"] == "checkout.session.completed":
        uid = (obj.get("metadata") or {}).get("galactus_user_id") or obj.get("client_reference_id")
        if uid:
            user = db.get(User, int(uid))
            if user:
                user.stripe_customer_id = obj.get("customer") or user.stripe_customer_id
                user.stripe_subscription_id = obj.get("subscription")
                # Wait for subscription.updated for authoritative status when available.
                db.commit()
    elif event["type"] in {"customer.subscription.updated", "customer.subscription.deleted"}:
        customer_id = obj.get("customer")
        user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
        if user:
            user.stripe_subscription_id = obj.get("id")
            user.subscription_status = "inactive" if event["type"].endswith("deleted") else obj.get("status", "inactive")
            db.commit()
    elif event["type"] == "invoice.payment_failed":
        customer_id = obj.get("customer")
        user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
        if user:
            user.subscription_status = "past_due"
            db.commit()
    return {"received": True}
