import { and, eq } from "drizzle-orm";
import { db } from "../db/index.js";
import {
    DEFAULT_NOTIFICATION_PREFS,
    notificationPreferences,
    notifications,
    users,
    type ChannelPref,
} from "../db/schema/index.js";
import { env } from "../env.js";
import { notificationEmail, sendMail } from "./mailer.js";
import { publishRealtime } from "./realtime.js";

export type NotifyUserInput = {
    userId: string;
    type: string;
    title: string;
    message: string;
    data?: Record<string, unknown>;
    priority?: number;
};

function mergeChannelPref(
    type: string,
    stored: Record<string, ChannelPref> | null | undefined,
    field: keyof ChannelPref,
): boolean {
    const base: ChannelPref = {
        ...(DEFAULT_NOTIFICATION_PREFS[type] ?? {
            inApp: true,
            email: false,
            slack: false,
            telegram: false,
        }),
        ...(stored?.[type] ?? {}),
    };
    return Boolean(base[field]);
}

async function loadPrefRow(userId: string) {
    const [row] = await db
        .select()
        .from(notificationPreferences)
        .where(eq(notificationPreferences.userId, userId))
        .limit(1);
    return row;
}

export async function notifyUser(input: NotifyUserInput): Promise<string> {
    const { userId, type, title, message, data = {}, priority = 0 } = input;
    const [row] = await db
        .insert(notifications)
        .values({
            userId,
            type,
            title,
            message,
            data,
            priority,
        })
        .returning({ id: notifications.id });
    const id = row?.id;
    if (!id)
        throw new Error("notify_insert_failed");

    await publishRealtime(userId, {
        type: "notification",
        notification: { id, type, title },
    });

    const prefRow = await loadPrefRow(userId);
    const prefs = {
        ...DEFAULT_NOTIFICATION_PREFS,
        ...(prefRow?.preferences ?? {}),
    };

    if (mergeChannelPref(type, prefs, "email")) {
        const [user] = await db
            .select({ email: users.email })
            .from(users)
            .where(and(eq(users.id, userId)))
            .limit(1);
        if (user?.email) {
            await sendMail(
                notificationEmail({
                    to: user.email,
                    subject: title,
                    title,
                    message,
                    appUrl: `${env.appUrl.replace(/\/$/, "")}/settings/notifications`,
                }),
            );
        }
    }

    const summary = message ? `${title}\n${message}` : title;
    if (mergeChannelPref(type, prefs, "slack") && prefRow?.slackWebhookUrl) {
        await postWebhook(prefRow.slackWebhookUrl, summary);
    }
    if (mergeChannelPref(type, prefs, "telegram") && prefRow?.telegramWebhookUrl) {
        await postWebhook(prefRow.telegramWebhookUrl, summary);
    }

    return id;
}

async function postWebhook(url: string, text: string): Promise<void> {
    try {
        await fetch(url, {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ text }),
            signal: AbortSignal.timeout(5000),
        });
    }
    catch {
        console.warn("notification_webhook_failed");
    }
}

export function describeLoginContext(
    userAgent: string | null | undefined,
    ip: string | null | undefined,
): string {
    const ua = (userAgent ?? "unknown device").slice(0, 120);
    const ipHint = ip ? ` from ${ip}` : "";
    return `Signed in on ${ua}${ipHint}.`;
}