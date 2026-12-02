"use client";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { useReducedMotion } from "motion/react";
import { ArrowRight, Check, Layers, LineChart, Lock, Radar, Sparkles, Workflow, } from "lucide-react";
import { BentoGrid, BentoGridItem } from "@/components/ui/bento-grid";
import { LandingProductPreview } from "@/components/marketing/landing-product-preview";
import { LandingFaq } from "@/components/marketing/landing-faq";
const sourceChips = [
    "Remote boards",
    "Company feeds",
    "Email alerts",
    "Curated catalogs",
];
const pipelineSteps = [
    {
        label: "Collect",
        icon: Radar,
        detail: "RSS, APIs, and presets from one catalog.",
    },
    {
        label: "Match",
        icon: LineChart,
        detail: "Scores tied to your indexed CV.",
    },
    {
        label: "Draft",
        icon: Sparkles,
        detail: "Tailored materials with source grounding.",
    },
    {
        label: "Approve",
        icon: Lock,
        detail: "Nothing submits until you confirm.",
    },
];
export function LandingPage() {
    const reduceMotion = useReducedMotion() ?? false;
    return (<div className="flex min-h-screen flex-col">
      <div className="relative flex flex-col bg-zinc-950 text-zinc-100">
        <header className="sticky top-0 z-30 border-b border-white/10 bg-zinc-950/80 backdrop-blur-xl">
          <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-6 py-4 md:px-10">
            <Link href="/" className="text-sm font-semibold tracking-tight text-white">
              JobAutomater
            </Link>
            <nav className="hidden items-center gap-8 text-sm text-zinc-400 md:flex" aria-label="Primary">
              <a href="#features" className="transition-colors hover:text-white">
                Features
              </a>
              <a href="#pipeline" className="transition-colors hover:text-white">
                Pipeline
              </a>
              <a href="#faq" className="transition-colors hover:text-white">
                FAQ
              </a>
            </nav>
            <div className="flex items-center gap-2" aria-label="Account">
              <ThemeToggle />
              <Button asChild variant="ghost" size="sm" className="cursor-pointer text-zinc-300 hover:bg-white/10 hover:text-white">
                <Link href="/login">Log in</Link>
              </Button>
              <Button
                asChild
                size="sm"
                variant="outline"
                className="cursor-pointer border-white/25 bg-transparent text-white hover:bg-white/10"
              >
                <Link href="/register">Create account</Link>
              </Button>
            </div>
          </div>
        </header>

        <section
          className="relative isolate min-h-[min(100svh,900px)] overflow-hidden px-6 pb-20 pt-12 md:px-10 md:pb-24 md:pt-16"
          aria-labelledby="landing-hero"
        >
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_80%_50%_at_50%_-20%,rgba(255,255,255,0.12),transparent)]" aria-hidden />
          <div className="landing-opentrain-grid pointer-events-none absolute inset-0" aria-hidden />

          <div className="relative z-10 mx-auto grid max-w-6xl items-center gap-14 lg:grid-cols-[1.05fr_0.95fr] lg:gap-16">
            <div className="text-center lg:text-left landing-fade-up">
              <p className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-4 py-1.5 text-xs font-medium text-zinc-300 backdrop-blur-sm">
                <span className="relative flex h-1.5 w-1.5 rounded-full bg-emerald-400">
                  {!reduceMotion && (
                    <span className="absolute inset-0 animate-ping rounded-full bg-emerald-400 opacity-60" />
                  )}
                </span>
                Approval-first job automation
              </p>

              <h1
                id="landing-hero"
                className="text-4xl font-semibold tracking-tight text-balance text-white sm:text-5xl md:text-6xl lg:text-[3.25rem] lg:leading-[1.08]"
              >
                Your job search, orchestrated.
              </h1>

              <p className="mx-auto mt-6 max-w-xl text-lg leading-relaxed text-zinc-400 md:text-xl lg:mx-0">
                Stop juggling tabs and copy-paste. We collect roles, score fit against your CV,
                draft grounded applications—and wait for your sign-off before anything goes out.
              </p>

              <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row lg:justify-start">
                <Button
                  asChild
                  size="lg"
                  className="group h-12 cursor-pointer border-0 bg-white px-8 text-zinc-950 hover:bg-zinc-100"
                >
                  <Link href="/register">
                    Start free
                    <ArrowRight className="ml-2 h-4 w-4 transition-transform group-hover:translate-x-0.5" aria-hidden />
                  </Link>
                </Button>
                <Button
                  asChild
                  size="lg"
                  variant="outline"
                  className="h-12 cursor-pointer border-white/20 bg-transparent px-8 text-white hover:bg-white/10"
                >
                  <Link href="/login">Sign in</Link>
                </Button>
              </div>

              <ul className="mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-zinc-500 lg:justify-start">
                {["No credit card", "GDPR-conscious", "You approve every apply"].map((t) => (
                  <li key={t} className="flex items-center gap-1.5">
                    <Check className="h-3.5 w-3.5 text-emerald-400/90" aria-hidden />
                    {t}
                  </li>
                ))}
              </ul>
            </div>

            <LandingProductPreview className="lg:justify-self-end" />
          </div>
        </section>

        <section
          className="border-y border-white/10 bg-zinc-900/50 px-6 py-8 md:px-10"
          aria-label="Supported sources"
        >
          <div className="mx-auto flex max-w-6xl flex-col items-center gap-4 sm:flex-row sm:justify-between">
            <p className="text-xs font-medium uppercase tracking-widest text-zinc-500">
              Works with your stack
            </p>
            <ul className="flex flex-wrap justify-center gap-2">
              {sourceChips.map((chip) => (
                <li
                  key={chip}
                  className="rounded-full border border-white/10 bg-white/5 px-4 py-1.5 text-xs text-zinc-400"
                >
                  {chip}
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>

      <div className="bg-background text-foreground">
      <section id="features" className="relative z-10 scroll-mt-24 px-6 py-20 md:px-10 md:py-28" aria-labelledby="features-heading">
        <div className="mx-auto max-w-6xl">
          <div className="mx-auto mb-14 max-w-2xl text-center">
            <p className="text-xs font-medium uppercase tracking-widest text-primary">
              Why JobAutomater
            </p>
            <h2 id="features-heading" className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
              Premium automation, human judgment
            </h2>
            <p className="mt-4 text-muted-foreground md:text-lg">
              The polish of a modern SaaS landing—with the control model of a serious workflow tool.
            </p>
          </div>

          <BentoGrid>
            <BentoGridItem className="md:col-span-2" title="Curated job sources" description="Pick boards from our catalog during onboarding—no CSS selectors, no feed archaeology." icon={<Layers className="h-5 w-5 text-primary"/>} header={<div className="flex h-full min-h-[6rem] w-full flex-1 items-center justify-between rounded-lg border border-border/50 bg-gradient-to-br from-primary/15 via-muted/40 to-background p-4">
                  <Layers className="h-8 w-8 text-primary" aria-hidden/>
                  <div className="flex gap-1">
                    {["RSS", "API", "IMAP"].map((t) => (<span key={t} className="rounded-md bg-background/90 px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
                        {t}
                      </span>))}
                  </div>
                </div>}/>
            <BentoGridItem title="Match scores you can trust" description="Every role is ranked against your indexed CV with explainable fit—not a black box." icon={<LineChart className="h-5 w-5 text-primary"/>} header={<div className="flex h-full min-h-[6rem] items-end justify-end rounded-lg bg-muted/40 p-4">
                  <span className="text-4xl font-semibold tracking-tight text-primary">92</span>
                </div>}/>
            <BentoGridItem title="Grounded documents" description="CV and cover letter drafts trace back to your content. You confirm before anything ships." icon={<Sparkles className="h-5 w-5 text-primary"/>} header={<div className="min-h-[6rem] space-y-2 rounded-lg bg-muted/40 p-4 text-[10px] text-muted-foreground">
                  <p className="rounded border border-border/60 bg-background/80 px-2 py-1">
                    · Led API migration to event-driven stack
                  </p>
                  <p className="rounded border border-dashed border-primary/30 px-2 py-1">
                    Sourced from your CV — not invented
                  </p>
                </div>}/>
            <BentoGridItem className="md:col-span-2" title="Pipeline you can audit" description="Collect → match → draft → approve. Every step visible. Rate limits and gates built in." icon={<Workflow className="h-5 w-5 text-primary"/>} header={<div className="flex min-h-[6rem] items-center justify-center gap-3 rounded-lg bg-muted/30 px-4 text-xs text-muted-foreground">
                  {pipelineSteps.map((s) => (<span key={s.label} className="rounded-full border border-border/60 px-3 py-1">
                      {s.label}
                    </span>))}
                </div>}/>
          </BentoGrid>
        </div>
      </section>

      
      <section id="pipeline" className="relative z-10 scroll-mt-24 border-t border-border/50 bg-background px-6 py-20 md:px-10 md:py-28" aria-labelledby="pipeline-heading">
        <div className="mx-auto max-w-6xl">
          <div className="mx-auto mb-16 max-w-2xl text-center">
            <h2 id="pipeline-heading" className="text-3xl font-semibold tracking-tight sm:text-4xl">
              Four stages. Zero surprise submissions.
            </h2>
            <p className="mt-4 text-muted-foreground md:text-lg">
              Designed like the job search should have been—continuous, measured, and under your control.
            </p>
          </div>

          <ol className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {pipelineSteps.map((step, stepIndex) => (<li key={step.label} className="relative rounded-2xl border border-border bg-card p-6 shadow-sm">
                <span className="absolute -top-3 left-6 rounded-full border border-border bg-background px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
                  {String(stepIndex + 1).padStart(2, "0")}
                </span>
                <step.icon className="mb-4 h-6 w-6 text-primary" aria-hidden/>
                <h3 className="text-lg font-semibold tracking-tight text-foreground">{step.label}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{step.detail}</p>
              </li>))}
          </ol>
        </div>
      </section>

      
      <section id="faq" className="scroll-mt-24 border-t border-border/50 bg-muted/20 px-6 py-20 md:px-10 md:py-28" aria-labelledby="faq-heading">
        <div className="mx-auto max-w-6xl">
          <h2 id="faq-heading" className="text-center text-3xl font-semibold tracking-tight sm:text-4xl">
            Questions, answered
          </h2>
          <p className="mx-auto mt-4 mb-10 max-w-lg text-center text-muted-foreground">
            Straightforward policies for a product that touches your career data.
          </p>
          <LandingFaq />
        </div>
      </section>

      
      <section className="px-6 py-20 md:px-10 md:py-24" aria-labelledby="cta-heading">
        <div className="landing-cta-glow mx-auto max-w-4xl rounded-3xl border border-border/80 bg-card/60 px-8 py-14 text-center backdrop-blur-md md:px-16">
          <h2 id="cta-heading" className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Ready when you are
          </h2>
          <p className="mx-auto mt-4 max-w-md text-muted-foreground md:text-lg">
            Create an account, connect sources from the catalog, and let the pipeline run while you sleep.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Button asChild size="lg" className="group h-12 cursor-pointer px-8">
              <Link href="/register">
                Create free account
                <ArrowRight className="ml-2 h-4 w-4 group-hover:translate-x-0.5 transition-transform" aria-hidden/>
              </Link>
            </Button>
            <Button asChild size="lg" variant="ghost" className="h-12 cursor-pointer">
              <Link href="/login">I already have one</Link>
            </Button>
          </div>
        </div>
      </section>

      <footer className="mt-auto border-t border-border/50 px-6 py-10 md:px-10">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-sm text-muted-foreground">
            © {new Date().getFullYear()} JobAutomater
          </p>
          <div className="flex flex-wrap gap-6 text-sm text-muted-foreground">
            <Link href="/login" className="hover:text-foreground">
              Log in
            </Link>
            <Link href="/register" className="hover:text-foreground">
              Register
            </Link>
          </div>
        </div>
      </footer>
      </div>
    </div>);
}
export default LandingPage;
