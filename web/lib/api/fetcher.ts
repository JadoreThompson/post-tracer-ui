/** Custom fetch used by every orval-generated request (see orval.config.ts). */

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    /** True when the API couldn't be reached at all (vs. the API returning an error). */
    readonly unavailable = false,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function errorDetail(body: unknown, status: number): string {
  let detail = (body as { detail?: unknown } | null)?.detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors
    detail = detail.map((d) => (d && typeof d === "object" && "msg" in d ? String(d.msg) : String(d))).join("; ");
  }
  return detail ? `${detail} (${status})` : `API returned HTTP ${status}`;
}

export const apiFetch = async <T>(url: string, init?: RequestInit): Promise<T> => {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("Can't reach the Post Tracer UI server", 0, true);
  }
  const text = await response.text();
  let body: unknown = undefined;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!response.ok) {
    const unavailable = response.headers.get("x-pt-upstream") === "unreachable";
    const message = unavailable
      ? String((body as { detail?: string })?.detail ?? "API unreachable")
      : errorDetail(body, response.status);
    throw new ApiError(message, response.status, unavailable);
  }
  return body as T;
};

export default apiFetch;
