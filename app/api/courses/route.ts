import { nodeApiUrl } from "@/lib/node-api";
import { stripSourceUrls } from "@/lib/course-index";

export async function GET() {
try {
const upstream = await fetch(nodeApiUrl("/api/courses"), {
cache: "no-store",
headers: {
Accept: "application/json",
},
});


const payload: unknown = await upstream.json();

return Response.json(stripSourceUrls(payload), {
  status: upstream.status,
  headers: {
    "Cache-Control": "no-store",
  },
});


} catch (error) {
console.error("Courses API unavailable:", error);


return Response.json(
  { error: "Courses API unavailable" },
  { status: 503 },
);


}
}
