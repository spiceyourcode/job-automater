import * as Sentry from "@sentry/nextjs";
import { sentryEdgeOptions } from "./lib/sentry-options";

Sentry.init(sentryEdgeOptions);
