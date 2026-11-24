import path from "node:path";
import type { NextConfig } from "next";
import { staticSecurityHeaders } from "./lib/securityHeaders";

// The browser only ever talks to this Next.js app. /api/* is proxied to the
// FastAPI backend, so the backend needs no CORS setup and no URL is exposed.
const BACKEND_URL = (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/+$/, "");

// Pin the project root to this folder so a stray lockfile higher up (e.g. in $HOME) is never picked up.
const ROOT = path.resolve(__dirname);

const nextConfig: NextConfig = {
  outputFileTracingRoot: ROOT,
  poweredByHeader: false,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    root: ROOT,
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // S3: security headers on every page (the CSP with its nonce is set per request in proxy.ts).
  // /api/* is left to the backend, which sends its own stricter set (backend/security/headers.py).
  async headers() {
    return [{ source: "/((?!api/).*)", headers: staticSecurityHeaders(process.env.VERCEL_ENV === "production") }];
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
};

export default nextConfig;
