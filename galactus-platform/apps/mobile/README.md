# GALACTUS MULTI mobile wrapper

This is a Capacitor shell for Android and iOS. It is not a compiled APK/IPA.

## Requirements
- A deployed GALACTUS MULTI HTTPS backend and website.
- Node.js and npm.
- Android Studio + Android SDK for Android builds.
- macOS + Xcode for iOS builds and signing.

## Build
1. Set `GALACTUS MULTI_SERVER_URL` to your real HTTPS app URL.
2. Run `npm install`.
3. Run `npx cap add android` and/or `npx cap add ios` (one time).
4. Run `npx cap sync`.
5. Run `npx cap open android` or `npx cap open ios`.
6. Build and sign a release in Android Studio / Xcode.

Do not ship a release until authentication, billing, API security, privacy,
crash handling and device testing are complete. Never embed API secrets in the app.
