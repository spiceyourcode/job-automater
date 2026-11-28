import * as Sentry from "@sentry/nextjs";
import { sentryClientOptions } from "./lib/sentry-options";

Sentry.init({
    ...sentryClientOptions,
    integrations: [
        Sentry.replayIntegration({
            maskAllText: true,
            maskAllInputs: true,
        }),
    ],
});

export const onRouterTransitionStart = Sentry.captureRouterTransitionStart;
