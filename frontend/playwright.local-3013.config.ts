import { defineConfig, devices } from "@playwright/test";

// PW_PORT / BACKEND_URL let a second checkout run the suite without sharing another session's servers.
const PORT = Number(process.env.PW_PORT ?? 3013);

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  timeout: 90_000,
  reporter: "list",
  use: {
    baseURL: `http://localhost:${PORT}`,
    channel: "chrome",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone-390", use: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } },
  ],
  webServer: {
    command: `npm run dev -- --port ${PORT}`,
    url: `http://localhost:${PORT}`,
    reuseExistingServer: false,
    timeout: 120_000,
    // The demo-trigger specs (tests/demo-triggers.spec.ts) need the demo-only buttons. Production builds leave it unset.
    env: { NEXT_PUBLIC_DEMO_TRIGGERS: "1", ...(process.env.BACKEND_URL ? { BACKEND_URL: process.env.BACKEND_URL } : {}) },
  },
});
