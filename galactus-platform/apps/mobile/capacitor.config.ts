import type { CapacitorConfig } from '@capacitor/cli';

// Set this to your deployed HTTPS GALACTUS website before building.
// Example: https://app.your-domain.com
const serverUrl = process.env.GALACTUS_SERVER_URL;

const config: CapacitorConfig = {
  appId: 'com.galactus.app',
  appName: 'GALACTUS',
  webDir: 'www',
  server: serverUrl ? { url: serverUrl, cleartext: false } : undefined,
  android: { allowMixedContent: false },
  ios: { contentInset: 'automatic' }
};
export default config;
