// "Ask someone to help me": a ready message with a link that opens BillBack in helper mode.
// Nothing is stored and nothing is sent by BillBack: the person sends the message from their own phone or email.
// No imports, so node --test can run it.

/** The query parameter that turns on "I'm helping someone else" when the link is opened. */
export const HELPER_PARAM = "helper";

/** The link to send: the site's home page with helper mode on. Only the origin is used, never the current page. */
export function helpLink(origin: string): string {
  const url = new URL("/", origin);
  url.searchParams.set(HELPER_PARAM, "1");
  return url.href;
}

/** True when a page was opened from a help link (?helper=1). */
export function helperFromSearch(search: string): boolean {
  return new URLSearchParams(search).get(HELPER_PARAM) === "1";
}

/**
 * The same address without the help-link parameter, as a path for history.replaceState.
 * Everything else in the address (other parameters, the #section) is kept.
 */
export function withoutHelperParam(href: string): string {
  const url = new URL(href);
  url.searchParams.delete(HELPER_PARAM);
  return url.pathname + url.search + url.hash;
}

/** A text-message link that opens the phone's messages app with the body filled in (works on iOS and Android). */
export function smsHref(body: string): string {
  return `sms:?&body=${encodeURIComponent(body)}`;
}

/** An email link with the subject and body filled in. */
export function mailtoHref(subject: string, body: string): string {
  return `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
