import { nodeApiUrl } from "@/lib/node-api";
import { stripSourceUrls } from "@/lib/course-index";

export async function GET(
  request: Request,
  { params }: { params: Promise<{ courseId: string }> },
) {
  const { courseId } = await params;
  if (!courseId) {
    return Response.json({ error: "Course ID is required" }, { status: 400 });
  }

  try {
    const headers = new Headers({ Accept: "application/json" });
    const cookie = request.headers.get("cookie");
    if (cookie) headers.set("Cookie", cookie);

    const upstream = await fetch(
      nodeApiUrl(`/api/courses/${encodeURIComponent(courseId)}`),
      { cache: "no-store", headers },
    );
    const payload: unknown = await upstream.json();

    return Response.json(stripSourceUrls(payload), {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch (error) {
    console.error("Course API unavailable:", error);
    return Response.json(
      {
        error: "Course API unavailable",
        details: error instanceof Error ? error.message : String(error),
      },
      { status: 503 },
    );
  }
}
