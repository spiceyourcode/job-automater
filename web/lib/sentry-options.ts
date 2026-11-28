import type { BrowserOptions, EdgeOptions, NodeOptions } from "@sentry/nextjs";

const dsn = process.env.NEXT_PUBLIC_SENTRY_DSN || undefined;
const tracesSampleRate = process.env.NODE_ENV === "development" ? 1.0 : 0.1;

const shared = {
    dsn,
    enabled: Boolean(dsn),
    environment: process.env.NODE_ENV,
    release: process.env.SENTRY_RELEASE || undefined,
    tracesSampleRate,
    dataCollection: {
        userInfo: false,
        cookies: false,
        httpHeaders: false,
        httpBodies: [],
        urlQueryParams: false,
    },
} satisfies EdgeOptions;

export const sentryServerOptions: NodeOptions = shared;

export const sentryEdgeOptions: EdgeOptions = shared;

export const sentryClientOptions: BrowserOptions = {
    ...shared,
    replaysSessionSampleRate: process.env.NODE_ENV === "development" ? 1.0 : 0.1,
    replaysOnErrorSampleRate: 1.0,
};
