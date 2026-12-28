# GALACTUS MULTI security status and launch checklist

This update adds baseline hardening to the source:
- production startup fails without a strong secret, HTTPS frontend origin, and non-SQLite database
- shorter access-token lifetime
- basic login/registration throttling (per process only)
- common browser security headers and no-store on API responses
- API docs disabled in production
- passwords require at least 12 characters and are capped at 72 characters for bcrypt compatibility
- container runs as a non-root user
- database password is supplied via deployment environment, not hard-coded
- owner-only endpoints remain role protected; owner creation is server-side only

IMPORTANT: this is not a security certification or proof the deployed site is secure.
The in-process rate limiter is not sufficient for a multi-instance public service.
Before accepting public users or payments, complete:
1. Independent penetration test and code review; fix all critical/high findings.
2. Replace in-process throttling with Redis/API-gateway limits and add bot/abuse protection.
3. Add MFA for owner/admin, secure password reset and email verification.
4. Add CSRF protections if authentication moves to cookies; carefully configure CORS.
5. Add immutable audit logs for admin actions, monitoring, alerting and incident response.
6. Use managed secrets, encrypted backups, database network isolation and restore drills.
7. Add dependency/container vulnerability scanning and a patch process.
8. Add privacy policy, terms, retention/deletion controls and applicable financial regulatory review.
9. Confirm HTTPS/TLS at the reverse proxy, secure proxy configuration and DNS protections.
10. Verify billing webhooks, payment-provider eligibility, market-data licenses and tenant isolation.
11. Keep real-money trading disabled until regulated broker integrations, risk controls and legal approvals exist.

Do not put secrets in Git, frontend code, ZIP downloads, chat, or screenshots.
Do not run the one-time owner bootstrap on an internet-exposed server until the deployment
environment is secured. Remove OWNER_PASSWORD from the environment immediately after bootstrap.
