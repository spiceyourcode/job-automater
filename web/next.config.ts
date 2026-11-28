import { withSentryConfig } from "@sentry/nextjs/config";
import type { NextConfig } from "next";
import path from "node:path";
import { loadEnvFile } from "node:process";
import { fileURLToPath } from "node:url";

const projectRoot = path.dirname(fileURLToPath(import.meta.url));
try {
    loadEnvFile(path.join(projectRoot, "../.env"));
}
catch {
    // The repo-root env file is optional. Next.js still reads web/.env*.
}

const nextConfig: NextConfig = {
    turbopack: {
        root: projectRoot,
    },
    allowedDevOrigins: ['192.168.0.105', '127.0.0.1', 'localhost'],
};

export default withSentryConfig(nextConfig, {
    org: "sharpmind-web",
    project: "job-automater-web",
    authToken: process.env.SENTRY_AUTH_TOKEN,
    silent: !process.env.CI,
    widenClientFileUpload: true,
    sourcemaps: {
        upload: Boolean(process.env.SENTRY_AUTH_TOKEN),
    },
});
