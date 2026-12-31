/**
 * Forwards `/api/v1/*` to the Post Tracer API.
 *
 * The API sends no CORS headers, so the browser can't call it directly. The
 * generated client calls this route instead, and the target comes from the
 * base URL saved in Settings (a cookie), falling back to the default.
 */
import { cookies } from "next/headers";
import { BASE_URL_COOKIE, DEFAULT_BASE_URL, normalizeBaseUrl, validateBaseUrl } from "@/lib/base-url";

const HOP_HEADERS = ["host", "connection", "content-length", "accept-encoding", "cookie"];

async function proxy(request: Request): Promise<Response> {
  const saved = (await cookies()).get(BASE_URL_COOKIE)?.value;
  const base = normalizeBaseUrl(saved && !validateBaseUrl(saved) ? saved : DEFAULT_BASE_URL);
  const incoming = new URL(request.url);
  const target = `${base}${incoming.pathname}${incoming.search}`;

  const headers = new Headers(request.headers);
  HOP_HEADERS.forEach((h) => headers.delete(h));
  const hasBody = !["GET", "HEAD"].includes(request.method);

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? await request.arrayBuffer() : undefined,
      redirect: "follow",
      cache: "no-store",
      signal: AbortSignal.timeout(15_000),
    });
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === "TimeoutError";
    const detail = timedOut ? `Timed out talking to ${base}` : `Can't reach the API at ${base}`;
    return Response.json({ detail }, { status: 502, headers: { "x-pt-upstream": "unreachable" } });
  }

  const out = new Headers(upstream.headers);
  ["content-encoding", "content-length", "transfer-encoding", "connection"].forEach((h) => out.delete(h));
  out.set("x-pt-base-url", base);
  return new Response(upstream.status === 204 ? null : upstream.body, { status: upstream.status, headers: out });
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as PUT, proxy as DELETE };
