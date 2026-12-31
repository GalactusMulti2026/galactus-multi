# GALACTUS MULTI — public multi-user SaaS foundation

This is the GALACTUS MULTI application. Authentication is provided by Neon Managed Auth (`@neon/auth`) and the FastAPI API verifies Neon EdDSA session JWTs against the branch JWKS endpoint. User demo portfolios, trades, subscription gating, Stripe Checkout/webhook hooks, PostgreSQL support, and the responsive dashboard remain in the application.

## Important scope
- Demo mode only. No real orders are routed to brokers or exchanges.
- Market prices/signals are illustrative placeholders, not live feeds or advice.
- Stripe is an integration scaffold. Configure and test it in Stripe test mode
  before accepting payments.
- This is a development foundation, not a production-certified trading system.
  Before public launch, complete security review, penetration testing, backups,
  monitoring, privacy terms, subscription/refund/cancellation flows, tax handling,
  market-data licensing, and jurisdiction-specific financial/legal review.

## Run locally
1. Set `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL` to the URLs for the same Neon branch. Set `NEON_AUTH_ISSUER` to the origin of that branch's Auth URL (the default is derived from `NEON_AUTH_BASE_URL`).
2. Add `http://localhost:8000` to that branch's Neon Auth trusted domains.
3. Set `SECRET_KEY` to a long random value and `DATABASE_URL` (default uses local SQLite; Docker uses PostgreSQL).
4. Install frontend dependencies and build the browser bundle: `npm install && npm run build`.
5. Install Python dependencies: `pip install -r requirements.txt`.
6. Run: `uvicorn app.main:app --reload`.
7. Open http://localhost:8000 for the public website, then visit http://localhost:8000/app for the dashboard.

## Docker
`docker compose up --build`

## Billing setup
Set `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, and `STRIPE_PRICE_ID`.
Create a recurring monthly price in Stripe. Configure a webhook endpoint at
`https://YOUR_DOMAIN/api/billing/webhook` for:
- checkout.session.completed
- customer.subscription.updated
- customer.subscription.deleted
- invoice.payment_failed

The app creates a Checkout Session at `POST /api/billing/checkout`.
The webhook is authoritative for subscription activation. Do not activate a
paid subscription based only on a browser redirect.

## API overview
- Sign-up, sign-in, sign-out and browser sessions are handled by Neon Auth; the application does not expose local password endpoints.
- `GET /api/me`
- `GET /api/markets`
- `GET /api/portfolio`
- `GET /api/trades`
- `POST /api/trades` (demo ledger only)
- `POST /api/billing/checkout`
- `POST /api/billing/webhook`
- `POST /api/billing/cancel` (cancels at period end)

All user data endpoints are authenticated with a Neon Auth bearer JWT verified against the configured JWKS. Trade records are filtered by the mapped local user ID. Never trust a user_id supplied by the browser. Legacy local accounts are linked only after Neon asserts that the sign-in email is verified.

## Production checklist
- Configure custom SMTP for production Neon Auth email delivery and decide whether email verification is required.
- Replace default secrets; enforce HTTPS and secure cookie/token policy.
- Confirm email verification and configure custom SMTP for production; add password reset, MFA/passkeys, rate limiting, bot
  protection, audit logs, admin support tooling and account deletion/export.
- Add database migrations (Alembic), connection pooling, backups and restore tests.
- Add CSRF protections if switching to cookie-based auth; tighten CORS.
- Use a dedicated secrets manager and encrypted broker credential vault.
- Add per-user risk limits, order validation, idempotency, reconciliation,
  kill switch and broker-specific adapter certification before any live trading.
- Have qualified counsel assess licensing, promotions, consumer protection,
  AML/KYC and cross-border availability in each launch market.


## GALACTUS MULTI domain configuration

Intended public domain: `YOUR-CHOSEN-GALACTUS MULTI-DOMAIN`
Set `FRONTEND_URL` to the HTTPS domain you actually register and deploy.
Also configure `www.YOUR-CHOSEN-GALACTUS MULTI-DOMAIN` to redirect to the canonical domain.

Before launch:
1. Register/purchase `YOUR-CHOSEN-GALACTUS MULTI-DOMAIN` through a domain registrar (this source package does not register or purchase it).
2. Point the domain's DNS records to your hosting provider.
3. Configure HTTPS/TLS certificates and force HTTPS.
4. Set `FRONTEND_URL=https://YOUR-CHOSEN-GALACTUS MULTI-DOMAIN` in the production environment.
5. Set strong production secrets, a production database, backups, monitoring and rate limits.
6. Verify billing, legal pages, privacy policy, and country-specific permissions before accepting subscribers.

Domain ownership, DNS, hosting and deployment are not completed by editing this source package.


## First GALACTUS MULTI owner account

The first owner is created only from the server, never through public registration.
Set `OWNER_EMAIL` and `OWNER_PASSWORD` as private server environment variables
(the password must be at least 16 characters), then run once from the project root:

```bash
python -m app.create_owner
```

The script refuses to create a second owner. Do not put owner credentials in source
control, a website form, screenshots, or chat. After bootstrapping the owner row, create the same email identity in Neon Auth. The API links the existing owner record only when the Neon JWT asserts that the email is verified. The local OWNER_PASSWORD is no longer used for sign-in; Neon Auth owns passwords and sessions. Public registration always creates ordinary `user` accounts.

Owner-only API:
- `GET /api/admin/overview`
- `GET /api/admin/users`
- `POST /api/admin/users/{id}/suspend`
- `POST /api/admin/users/{id}/restore`

These endpoints require a valid owner login token. This is a starter admin API,
not a complete production admin console; add MFA, audit logging, rate limits,
recovery controls and independent security testing before public launch.
