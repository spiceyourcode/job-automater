import * as Sentry from "@sentry/nextjs";
import { sentryServerOptions } from "./lib/sentry-options";

Sentry.init(sentryServerOptions);
