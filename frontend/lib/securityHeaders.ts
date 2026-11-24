// S3: the security headers for the web pages. proxy.ts sets the CSP (it needs a fresh nonce per request);
// next.config.ts sets the rest on every page. The API's own headers come from backend/security/headers.py.

/**
 * Content-Security-Policy for one page response. `nonce` is unique per request. `isProduction` (the production
 * deployment, always HTTPS) adds upgrade-insecure-requests; it is left off locally so http://localhost works.
 * No manifest-src: the app has no web app manifest (add `manifest-src 'self'` if one is added).
 */
export function contentSecurityPolicy(nonce: string, isDev: boolean, isProduction = false): string {
  return [
    "default-src 'self'",
    // 'strict-dynamic': scripts the nonced Next.js runtime loads are trusted; nothing else runs.
    // React needs eval only in development (server error stacks); production never sends 'unsafe-eval'.
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ""}`,
    // React and motion write style="" attributes (positions, transforms); a nonce can't cover attributes.
    "style-src 'self' 'unsafe-inline'",
    // data: for the policy page images (/api/policy/page), blob: for the bill preview and downloads.
    "img-src 'self' data: blob:",
    "font-src 'self'",
    "connect-src 'self'",
    "media-src 'self' blob:",
    "worker-src 'self' blob:",
    "frame-src 'none'",
    "frame-ancestors 'none'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    ...(isProduction ? ["upgrade-insecure-requests"] : []),
  ].join("; ");
}

/** Everything but the CSP. HSTS only on the production deployment (never localhost or previews). */
export function staticSecurityHeaders(isProduction: boolean): { key: string; value: string }[] {
  const headers = [
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "Referrer-Policy", value: "no-referrer" },
    { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
    { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
    { key: "X-Frame-Options", value: "DENY" },
  ];
  if (isProduction) headers.push({ key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" });
  return headers;
}
