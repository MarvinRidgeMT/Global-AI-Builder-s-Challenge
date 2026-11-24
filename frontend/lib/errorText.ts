import { ApiError } from "./api";
import { errorKey } from "./errors";
import type { Translate } from "./i18n";

/** Anything thrown -> an ApiError, so every screen handles failures the same way. */
export function asApiError(err: unknown): ApiError {
  return err instanceof ApiError ? err : new ApiError("failed", null);
}

/** The patient-facing message: translated by code; the backend's English text only when there's no known code. */
export function apiErrorText(err: ApiError, t: Translate): string {
  if (err.code === "rate_limited" && err.retryAfter) {
    return err.retryAfter >= 120
      ? t("err.rate_limited_wait_min", { minutes: Math.ceil(err.retryAfter / 60) })
      : t("err.rate_limited_wait", { seconds: err.retryAfter });
  }
  const key = errorKey(err);
  if (key) return t(key);
  return err.message || t("err.server_error");
}
