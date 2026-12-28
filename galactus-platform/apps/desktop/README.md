# GALACTUS MULTI Windows desktop shell

This project creates a Windows installer that opens the deployed GALACTUS MULTI HTTPS app.
It is source scaffolding, not a built/signed installer.

## Build
1. Deploy the GALACTUS MULTI backend and confirm the HTTPS URL works.
2. Install Node.js, then run `npm install`.
3. Set `GALACTUS MULTI_SERVER_URL` to the deployed URL.
4. Run `npm run dist` to produce a Windows installer under `dist/`.

Test the installer on clean Windows machines before publishing. Code-signing
and a verified production URL are required for a trustworthy public release.
