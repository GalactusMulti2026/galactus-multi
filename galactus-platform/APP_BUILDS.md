# GALACTUS MULTI app delivery status

Included in this package:
- Responsive web app with installable PWA manifest and basic static-shell caching.
- Android/iOS Capacitor wrapper source.
- Windows Electron desktop wrapper source.
- A download landing page at `/static/download.html`.

Not included:
- A compiled Android APK, iOS IPA/App Store release, or Windows EXE/MSI.
- Production hosting/domain, app-store accounts, signing certificates, or live market feeds.

The mobile and desktop wrappers load the hosted HTTPS GALACTUS MULTI web app. Deploy and
secure the backend first, set `GALACTUS MULTI_SERVER_URL`, then build/sign each platform.
The present trading backend is a demo starter: it does not place live broker orders,
and sample market figures/signals are not live or verified.

Before public launch, complete independent security testing, privacy/legal review,
subscription/payment-provider setup, licensed market-data integration, and platform QA.
