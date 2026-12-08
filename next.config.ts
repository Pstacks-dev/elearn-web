import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  turbopack: {
    root: process.cwd(),
  },
  outputFileTracingIncludes: {
    "/*": ["./data/nerdc-curriculum-index.json"],
    "/courses/\\[courseId\\]": [
      "./output/courses/jss1/**/*.json",
      "./output/courses/jss2/**/*.json",
      "./output/courses/jss3/**/*.json",
      "./output/courses/ss1/**/*.json",
      "./output/courses/ss2/**/*.json",
      "./output/courses/ss3/**/*.json",
    ],
  },
};

export default nextConfig;
