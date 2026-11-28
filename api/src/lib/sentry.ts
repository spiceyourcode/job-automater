import * as Sentry from "@sentry/node";
import { nodeProfilingIntegration } from "@sentry/profiling-node";
import { env } from "../env.js";
import { scrubForLog } from "./logger.js";
let initialized = false;
const PII_HINT = /\b(body_text|tailored_cv|cover_letter|password|authorization|bearer\s+[a-z0-9._-]+)\b/i;
function scrubEvent(event: Sentry.ErrorEvent): Sentry.ErrorEvent | null {
    if (event.request) {
        delete event.request.cookies;
        delete event.request.headers;
        delete event.request.data;
        delete event.request.query_string;
    }
    if (event.user) {
        delete event.user.email;
        delete event.user.ip_address;
        delete event.user.username;
    }
    if (event.extra) {
        event.extra = scrubForLog(event.extra) as Record<string, unknown>;
    }
    if (event.contexts) {
        event.contexts = scrubForLog(event.contexts) as typeof event.contexts;
    }
    if (event.breadcrumbs) {
        event.breadcrumbs = event.breadcrumbs.map((b) => {
            const data = b.data
                ? (scrubForLog(b.data) as Record<string, unknown>)
                : undefined;
            let message = b.message;
            if (message && PII_HINT.test(message)) {
                message = "[redacted]";
            }
            return { ...b, data, message };
        });
    }
    return event;
}
export function initSentry(): void {
    if (initialized || !env.sentryDsn)
        return;
    const tracesSampleRate = env.nodeEnv === "production" ? 0.1 : 1.0;
    Sentry.init({
        dsn: env.sentryDsn,
        environment: env.nodeEnv,
        release: process.env.SENTRY_RELEASE || undefined,
        tracesSampleRate,
        profileSessionSampleRate: tracesSampleRate,
        integrations: [nodeProfilingIntegration()],
        dataCollection: {
            userInfo: false,
            cookies: false,
            httpHeaders: false,
            httpBodies: [],
            urlQueryParams: false,
        },
        beforeSend(event) {
            return scrubEvent(event);
        },
        beforeBreadcrumb(breadcrumb) {
            if (breadcrumb.data) {
                breadcrumb.data = scrubForLog(breadcrumb.data) as Record<string, unknown>;
            }
            if (breadcrumb.message && PII_HINT.test(breadcrumb.message)) {
                breadcrumb.message = "[redacted]";
            }
            return breadcrumb;
        },
    });
    initialized = true;
    console.info(JSON.stringify({
        ts: new Date().toISOString(),
        level: "info",
        event: "sentry_initialized",
        env: env.nodeEnv,
    }));
}
export function captureUnhandled(err: unknown): void {
    if (!initialized)
        return;
    Sentry.captureException(err);
}
export async function flushSentry(): Promise<void> {
    if (!initialized)
        return;
    await Sentry.flush(2000);
}
export function scrubSentryEventForTest(event: Sentry.ErrorEvent): Sentry.ErrorEvent | null {
    return scrubEvent(event);
}
export { Sentry };
