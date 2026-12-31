/** API base URL handling, shared by the proxy route and the Settings page. */

export const DEFAULT_BASE_URL = process.env.NEXT_PUBLIC_POST_TRACER_API_URL || "http://localhost:8888";
export const BASE_URL_COOKIE = "pt-base-url";
export const API_PREFIX = "/api/v1";

/** Return an error message, or null if `value` is a usable base URL. */
export function validateBaseUrl(value: string): string | null {
  try {
    const url = new URL(value);
    if ((url.protocol === "http:" || url.protocol === "https:") && url.host) return null;
  } catch {}
  return "Use an absolute http(s) URL, e.g. http://localhost:8888";
}

/** The server root for `value`; a URL ending in the API prefix would double it. */
export function normalizeBaseUrl(value: string): string {
  let url = value.trim().replace(/\/+$/, "");
  if (url.endsWith(API_PREFIX)) url = url.slice(0, -API_PREFIX.length).replace(/\/+$/, "");
  return url;
}

export function hostLabel(baseUrl: string): string {
  try {
    return new URL(baseUrl).host || baseUrl;
  } catch {
    return baseUrl;
  }
}
