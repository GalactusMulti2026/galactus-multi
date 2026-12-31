import { createAuthClient } from "@neon/auth";

const authUrl = document.querySelector('meta[name="neon-auth-url"]')?.content;
if (!authUrl) {
  throw new Error("Neon Auth is not configured. Set NEON_AUTH_BASE_URL in the app page.");
}
export const authClient = createAuthClient(authUrl);
