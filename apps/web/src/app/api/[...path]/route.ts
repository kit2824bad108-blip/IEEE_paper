import type { NextRequest } from "next/server";

const BACKEND = process.env.API_URL ?? "http://127.0.0.1:8000";
const TOKEN = process.env.SGA_API_TOKEN ?? "dev-token";

async function proxy(
  request: NextRequest,
  context: { params: { path: string[] } },
): Promise<Response> {
  const suffix = context.params.path.join("/");
  const normalizedSuffix = suffix.startsWith("api/") ? suffix : `api/${suffix}`;
  const base = BACKEND.replace(/\/api\/?$/, "");
  const target = `${base}/${normalizedSuffix}${request.nextUrl.search}`;
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("content-length");
  headers.set("authorization", `Bearer ${TOKEN}`);

  const init: RequestInit = {
    method: request.method,
    headers,
    cache: "no-store",
  };
  if (!["GET", "HEAD"].includes(request.method)) {
    init.body = await request.arrayBuffer();
  }

  try {
    const response = await fetch(target, init);
    const responseHeaders = new Headers();
    const contentType = response.headers.get("content-type");
    if (contentType) responseHeaders.set("content-type", contentType);
    const disposition = response.headers.get("content-disposition");
    if (disposition) responseHeaders.set("content-disposition", disposition);
    return new Response(response.body, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch {
    return new Response(
      JSON.stringify({
        type: "https://skillgap.ai/problems/upstream-unavailable",
        title: "API unavailable",
        status: 502,
        detail: "The SkillGapAI API could not be reached.",
      }),
      { status: 502, headers: { "content-type": "application/problem+json" } },
    );
  }
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as PATCH, proxy as DELETE };
