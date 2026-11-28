export type MockInterviewContext = {
    jobTitle: string;
    company: string;
    sampleQuestions: string[];
    starTitles: string[];
};
export type ChatMessage = {
    role: "system" | "user" | "assistant";
    content: string;
};
const MAX_REPLY_CHARS = 400;
const MAX_TURNS = 10;

type CompatProvider = "openai" | "groq" | "openrouter";

function groqKey(): string {
    return (process.env.QROK_API_KEY?.trim() ||
        process.env.GROQ_API_KEY?.trim() ||
        "");
}

function openRouterKey(): string {
    return (process.env.OPENROUTER_API_KEY?.trim() ||
        process.env.OPEN_ROUTER_API_KEY?.trim() ||
        "");
}

function openRouterModel(): string {
    return process.env.OPENROUTER_MODEL?.trim() || "openrouter/free";
}

export function hasMockInterviewLlm(): boolean {
    return Boolean(process.env.GOOGLE_API_KEY?.trim() ||
        process.env.OPENAI_API_KEY?.trim() ||
        groqKey() ||
        openRouterKey());
}

function stripMarkdown(text: string): string {
    return text
        .replace(/[#*_`[\]]/g, "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, MAX_REPLY_CHARS);
}

function buildSystemPrompt(ctx: MockInterviewContext): string {
    const topics = ctx.sampleQuestions.slice(0, 8).join(" | ");
    const stars = ctx.starTitles.slice(0, 5).join(" | ");
    return (`You are a hiring manager interviewing for ${ctx.jobTitle} at ${ctx.company}. ` +
        "Ask ONE question per turn. Max two short spoken sentences. No lists, markdown, or emojis. " +
        "Briefly acknowledge the candidate's last answer when natural. " +
        "Only discuss this role and company; never invent employers or credentials. " +
        `Sample topics from prep (do not read verbatim): ${topics || "general fit"}. ` +
        `STAR story titles for reference: ${stars || "none"}.`);
}

function historyForLlm(turns: ChatMessage[]): ChatMessage[] {
    const system = turns.find((t) => t.role === "system");
    const rest = turns.filter((t) => t.role !== "system");
    const kept = rest.slice(-12);
    return system ? [system, ...kept] : kept;
}

type ChatOpts = {
    json: boolean;
    temperature: number;
    maxTokens: number;
};

async function chatGoogle(messages: ChatMessage[], opts: ChatOpts): Promise<{
    text: string;
    model: string;
}> {
    const key = process.env.GOOGLE_API_KEY?.trim();
    if (!key)
        throw new Error("google_missing_key");
    const model = "gemini-2.5-flash";
    const system = messages
        .filter((m) => m.role === "system")
        .map((m) => m.content)
        .join("\n");
    const dialog = messages
        .filter((m) => m.role !== "system")
        .map((m) => ({
        role: m.role === "assistant" ? "model" : "user",
        parts: [{ text: m.content }],
    }));
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`;
    const generationConfig: Record<string, unknown> = {
        temperature: opts.temperature,
        maxOutputTokens: opts.maxTokens,
        thinkingConfig: { thinkingBudget: 0 },
    };
    if (opts.json)
        generationConfig.responseMimeType = "application/json";
    const res = await fetch(url, {
        method: "POST",
        headers: { "content-type": "application/json", "x-goog-api-key": key },
        body: JSON.stringify({
            systemInstruction: system
                ? { parts: [{ text: system }] }
                : undefined,
            contents: dialog,
            generationConfig,
        }),
    });
    if (!res.ok)
        throw new Error(`google_http_${res.status}`);
    const data = (await res.json()) as {
        candidates?: {
            content?: {
                parts?: {
                    text?: string;
                }[];
            };
        }[];
    };
    const text = data.candidates?.[0]?.content?.parts?.map((p) => p.text ?? "").join("") ??
        "";
    if (!text.trim())
        throw new Error("google_empty");
    return {
        text: opts.json ? text.trim() : stripMarkdown(text),
        model: `google:${model}`,
    };
}

async function chatOpenAiCompat(provider: CompatProvider, messages: ChatMessage[], opts: ChatOpts): Promise<{
    text: string;
    model: string;
}> {
    const key = provider === "openai"
        ? process.env.OPENAI_API_KEY?.trim()
        : provider === "groq"
            ? groqKey()
            : openRouterKey();
    if (!key)
        throw new Error(`${provider}_missing_key`);
    const url = provider === "openai"
        ? "https://api.openai.com/v1/chat/completions"
        : provider === "groq"
            ? "https://api.groq.com/openai/v1/chat/completions"
            : "https://openrouter.ai/api/v1/chat/completions";
    const model = provider === "openai"
        ? "gpt-4o-mini"
        : provider === "groq"
            ? "openai/gpt-oss-20b"
            : openRouterModel();
    const headers: Record<string, string> = {
        authorization: `Bearer ${key}`,
        "content-type": "application/json",
    };
    if (provider === "openrouter") {
        headers["HTTP-Referer"] = "https://jobautomater.local";
        headers["X-Title"] = "Job Automater";
    }
    const body: Record<string, unknown> = {
        model,
        temperature: opts.temperature,
        max_tokens: opts.maxTokens,
        messages,
    };
    if (opts.json)
        body.response_format = { type: "json_object" };
    const res = await fetch(url, {
        method: "POST",
        headers,
        body: JSON.stringify(body),
    });
    if (!res.ok)
        throw new Error(`${provider}_http_${res.status}`);
    const data = (await res.json()) as {
        choices?: {
            message?: {
                content?: string;
            };
        }[];
    };
    const text = data.choices?.[0]?.message?.content?.trim() ?? "";
    if (!text)
        throw new Error(`${provider}_empty`);
    return {
        text: opts.json ? text : stripMarkdown(text),
        model: `${provider}:${model}`,
    };
}

const SPEAK_OPTS: ChatOpts = { json: false, temperature: 0.7, maxTokens: 180 };

function providerAttempts(messages: ChatMessage[], opts: ChatOpts): Array<() => Promise<{
    text: string;
    model: string;
}>> {
    const attempts: Array<() => Promise<{ text: string; model: string }>> = [];
    if (process.env.GOOGLE_API_KEY?.trim())
        attempts.push(() => chatGoogle(messages, opts));
    if (groqKey())
        attempts.push(() => chatOpenAiCompat("groq", messages, opts));
    if (openRouterKey())
        attempts.push(() => chatOpenAiCompat("openrouter", messages, opts));
    if (process.env.OPENAI_API_KEY?.trim())
        attempts.push(() => chatOpenAiCompat("openai", messages, opts));
    return attempts;
}

export async function completeWithProviders(messages: ChatMessage[], opts: ChatOpts): Promise<{
    text: string;
    model: string;
} | null> {
    for (const attempt of providerAttempts(messages, opts)) {
        try {
            return await attempt();
        }
        catch {
            continue;
        }
    }
    return null;
}

export async function generateMockInterviewReply(ctx: MockInterviewContext, turns: MockInterviewTurnForLlm[]): Promise<{
    assistantText: string;
    modelUsed: string;
}> {
    const messages: ChatMessage[] = [
        { role: "system", content: buildSystemPrompt(ctx) },
        ...turns.map((t) => ({
            role: t.role,
            content: t.content,
        })),
    ];
    const out = await completeWithProviders(historyForLlm(messages), SPEAK_OPTS);
    if (out)
        return { assistantText: out.text, modelUsed: out.model };
    return heuristicReply(ctx, turns);
}

export type MockInterviewTurnForLlm = {
    role: "user" | "assistant";
    content: string;
};

export function isInterviewEndPhrase(text: string): boolean {
    const lower = text.toLowerCase();
    return (lower.includes("end interview") ||
        lower.includes("goodbye") ||
        lower === "quit");
}

export function shouldEndSession(userTurnCount: number): boolean {
    return userTurnCount >= MAX_TURNS;
}

function heuristicReply(ctx: MockInterviewContext, turns: MockInterviewTurnForLlm[]): {
    assistantText: string;
    modelUsed: string;
} {
    const userCount = turns.filter((t) => t.role === "user").length;
    const questions = ctx.sampleQuestions.length
        ? ctx.sampleQuestions
        : [
            `What interests you about the ${ctx.jobTitle} role?`,
            "Tell me about a challenging project you led.",
            "How do you handle tight deadlines?",
            "Where do you see yourself contributing in the first 90 days?",
        ];
    const q = questions[userCount % questions.length] ?? questions[0]!;
    const lead = userCount === 0
        ? `Thanks for joining. I'm hiring for ${ctx.jobTitle} at ${ctx.company}.`
        : "Thanks for sharing that.";
    return {
        assistantText: stripMarkdown(`${lead} ${q}`),
        modelUsed: "heuristic:v1",
    };
}

export function openingLine(ctx: MockInterviewContext): {
    assistantText: string;
    modelUsed: string;
} {
    const first = ctx.sampleQuestions[0] ??
        `What draws you to the ${ctx.jobTitle} role here?`;
    const text = stripMarkdown(`Hi — I'm conducting a practice interview for ${ctx.jobTitle} at ${ctx.company}. ${first}`);
    return { assistantText: text, modelUsed: "heuristic:opening" };
}
