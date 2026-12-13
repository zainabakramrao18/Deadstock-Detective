import type { NextConfig } from "next";

const localApi = process.env.INVENTORY_API_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  poweredByHeader: false,
  async rewrites() {
    if (process.env.VERCEL && !process.env.INVENTORY_API_URL) return [];
    return [{ source: "/v1/:path*", destination: localApi + "/v1/:path*" }];
  },
};

export default config;
