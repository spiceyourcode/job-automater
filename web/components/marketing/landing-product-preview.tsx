"use client";

import { cn } from "@/lib/utils";

const mockJobs = [
    { title: "Senior Backend Engineer", company: "Northwind", score: 92, remote: true },
    { title: "Platform Engineer", company: "Lumen", score: 88, remote: true },
    { title: "Staff Python Developer", company: "Acme Labs", score: 81, remote: false },
];

export function LandingProductPreview({ className }: { className?: string }) {
    return (
        <div
            className={cn(
                "relative mx-auto w-full max-w-lg landing-fade-up landing-delay-2 lg:mx-0 lg:max-w-none",
                className,
            )}
        >
            <div
                className="pointer-events-none absolute -inset-6 rounded-[2rem] bg-white/[0.04] blur-3xl"
                aria-hidden
            />
            <div className="landing-product-opentrain relative overflow-hidden rounded-2xl border border-white/10 bg-zinc-900/90 shadow-2xl shadow-black/50">
                <div className="flex items-center gap-2 border-b border-white/10 bg-zinc-950/80 px-4 py-3">
                    <span className="h-2.5 w-2.5 rounded-full bg-zinc-600" aria-hidden />
                    <span className="h-2.5 w-2.5 rounded-full bg-zinc-500" aria-hidden />
                    <span className="h-2.5 w-2.5 rounded-full bg-zinc-400" aria-hidden />
                    <span className="ml-2 flex-1 truncate rounded-md border border-white/10 bg-zinc-950 px-3 py-1 text-[10px] text-zinc-500">
                        jobautomater.app/dashboard
                    </span>
                </div>

                <div className="space-y-4 p-5 sm:p-6">
                    <div className="flex items-center justify-between gap-3">
                        <div>
                            <p className="text-xs font-medium uppercase tracking-wide text-zinc-500">
                                Today&apos;s pipeline
                            </p>
                            <p className="text-lg font-semibold tracking-tight text-white">Matched for you</p>
                        </div>
                        <span className="rounded-full border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] font-medium text-zinc-300">
                            3 awaiting review
                        </span>
                    </div>

                    <ul className="space-y-2" aria-hidden>
                        {mockJobs.map((job) => (
                            <li
                                key={job.title}
                                className="flex items-center gap-3 rounded-xl border border-white/10 bg-zinc-950/60 px-3 py-3 transition-colors hover:border-white/20"
                            >
                                <div
                                    className={cn(
                                        "flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-sm font-semibold",
                                        job.score >= 90
                                            ? "bg-emerald-500/15 text-emerald-300"
                                            : "bg-zinc-800 text-zinc-300",
                                    )}
                                >
                                    {job.score}
                                </div>
                                <div className="min-w-0 flex-1">
                                    <p className="truncate text-sm font-medium text-white">{job.title}</p>
                                    <p className="truncate text-xs text-zinc-500">
                                        {job.company}
                                        {job.remote ? " · Remote" : ""}
                                    </p>
                                </div>
                                <span className="hidden text-[10px] font-medium uppercase tracking-wide text-zinc-500 sm:inline">
                                    Review
                                </span>
                            </li>
                        ))}
                    </ul>

                    <div className="rounded-xl border border-dashed border-white/15 bg-white/[0.03] px-4 py-3 text-center">
                        <p className="text-xs text-zinc-500">
                            Documents grounded in your CV ·{" "}
                            <span className="font-medium text-zinc-200">Approve to apply</span>
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
}