import { nodeApiUrl } from "@/lib/node-api";

export async function GET(request: Request) {
  const headers = new Headers({ Accept: "application/json" });
  const cookie = request.headers.get("cookie");
  if (cookie) headers.set("Cookie", cookie);

  try {
    const upstream = await fetch(nodeApiUrl("/auth/me"), {
      headers,
      cache: "no-store",
    });

    if (upstream.status === 401) {
      return Response.redirect(new URL("/signup", request.url), 307);
    }

    if (!upstream.ok) {
      return Response.json(
        { message: "We could not verify your account. Please try again." },
        { status: 503 },
      );
    }

    return Response.redirect(new URL("/courses", request.url), 307);
  } catch {
    return Response.json(
      { message: "Authentication is unavailable. Please try again shortly." },
      { status: 503 },
    );
  }
}
