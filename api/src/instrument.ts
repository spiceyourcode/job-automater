import { initSentry } from "./lib/sentry.js";

// Loaded with --import so Sentry starts before Hono is imported.
initSentry();
