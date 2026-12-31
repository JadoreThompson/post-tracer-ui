import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // FastAPI collection routes end in "/" (e.g. /api/v1/campaigns/); keep them intact for the proxy.
  skipTrailingSlashRedirect: true,
};

export default nextConfig;
