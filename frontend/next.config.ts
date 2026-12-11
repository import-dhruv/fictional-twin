import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Keep file tracing scoped to this app even though a parent dir has a lockfile.
  outputFileTracingRoot: process.cwd(),
};

export default nextConfig;
