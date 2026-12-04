import { describe, expect, it } from "vitest";
import { cvDocumentToHtml, parseCvDocument } from "./cv-document.js";

const SAMPLE = `# Frankline Omari
## Target: Database Software Engineer at Neptune Software Ltd
## Contact
- franklineomari@gmail.com
- Nakuru, Kenya (remote OK)
## Professional Summary
Developed REST APIs and database functionality for product catalogue and checkout workflows.
## Work Experience
- Built web applications, backend services and REST APIs using React, JavaScript, Python, Django and Node.js.
- Implemented RAG, business-scoped access, webhook security, rate limiting and call monitoring.
## Skills
Python, Django, PostgreSQL, React
## Education
Bachelor of Science, Computer Science — Chuka University
`;

describe("parseCvDocument", () => {
    it("maps markdown headings into a structured CV model", () => {
        const model = parseCvDocument(SAMPLE);
        expect(model.name).toBe("Frankline Omari");
        expect(model.subtitle).toContain("Neptune");
        expect(model.contact[0]).toContain("franklineomari@gmail.com");
        expect(model.sections.map((s) => s.heading.toLowerCase())).toEqual(expect.arrayContaining([
            "professional summary",
            "work experience",
            "skills",
            "education",
        ]));
        const exp = model.sections.find((s) => s.heading.toLowerCase().includes("experience"));
        expect(exp?.items.some((i) => i.includes("Django"))).toBe(true);
    });
    it("emits semantic HTML without inventing content", () => {
        const html = cvDocumentToHtml(SAMPLE, "modern");
        expect(html).toContain("<h1>Frankline Omari</h1>");
        expect(html).toContain("PostgreSQL");
        expect(html).not.toContain("TotallyFakeCorp");
        expect(html).toContain("<ul>");
    });
    it("parses volunteer, achievements, technical skills, and languages", () => {
        const model = parseCvDocument(`# Name
TECHNICAL SKILLS
Languages: Python, TypeScript
Frontend: React, Next.js
VOLUNTEER EXPERIENCE
STEM Trainer | Women In Steam
ACHIEVEMENTS
MediMap Care — 2nd place
LANGUAGES
English & Swahili fluent / Spanish basic
`);
        const headings = model.sections.map((s) => s.heading.toLowerCase());
        expect(headings).toEqual(expect.arrayContaining([
            "technical skills",
            "volunteer experience",
            "achievements",
            "languages",
        ]));
        const skills = model.sections.find((s) => s.heading.toLowerCase().includes("skill"));
        expect(skills?.items.some((i) => i.includes("Python"))).toBe(true);
        const langs = model.sections.find((s) => s.heading.toLowerCase() === "languages");
        expect(langs?.items.join(" ")).toMatch(/Swahili/);
    });
});