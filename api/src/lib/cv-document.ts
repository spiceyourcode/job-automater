export type CvSectionKind = "summary" | "skills" | "list" | "prose";

export type CvSection = {
    heading: string;
    kind: CvSectionKind;
    items: string[];
};

export type CvDocumentModel = {
    name: string;
    subtitle: string;
    contact: string[];
    sections: CvSection[];
};

const SECTION_HEADINGS = [
    "professional summary",
    "summary",
    "work experience",
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "volunteer experience",
    "volunteer",
    "achievements",
    "technical skills",
    "languages",
    "contact",
];

function isHeadingLine(raw: string): boolean {
    const line = raw.trim().replace(/[:]+$/, "");
    if (line.startsWith("#"))
        return true;
    const bare = line.replace(/^=+$/, "").replace(/^-+$/, "").trim().toLowerCase();
    if (!bare)
        return false;
    if (SECTION_HEADINGS.includes(bare))
        return true;
    if (/^[A-Z][A-Z \-]{3,}$/.test(line) && line.length < 40)
        return SECTION_HEADINGS.includes(line.toLowerCase());
    return false;
}

function headingKind(heading: string): CvSectionKind {
    const h = heading.toLowerCase();
    if (h.includes("summary") || h.includes("about"))
        return "summary";
    if (h.includes("skill"))
        return "skills";
    if (
        h.includes("experience") ||
        h.includes("project") ||
        h.includes("education") ||
        h.includes("certif") ||
        h.includes("volunteer") ||
        h.includes("achievement") ||
        h.includes("award") ||
        h.includes("language")
    )
        return "list";
    return "prose";
}

function stripHeadingMarks(line: string): string {
    return line
        .replace(/^#{1,3}\s*/, "")
        .replace(/^[0-9]+\.\s+/, "")
        .replace(/^[-*•●]\s+/, "")
        .trim();
}

export function parseCvDocument(text: string): CvDocumentModel {
    const lines = text.replace(/\r/g, "").split("\n");
    let name = "";
    let subtitle = "";
    const contact: string[] = [];
    const sections: CvSection[] = [];
    const stack: CvSection[] = [];
    let mode: "start" | "contact" | "body" = "start";

    const closeSection = () => {
        const last = stack.pop();
        if (last && last.items.length > 0)
            sections.push(last);
    };

    const openSection = (heading: string): boolean => {
        closeSection();
        const title = stripHeadingMarks(heading).replace(/-+$/g, "").trim();
        if (!title || title.toLowerCase() === "contact") {
            mode = "contact";
            return false;
        }
        mode = "body";
        stack.push({ heading: title, kind: headingKind(title), items: [] });
        return true;
    };

    const addItem = (item: string) => {
        const last = stack[stack.length - 1];
        if (last)
            last.items.push(item);
        else {
            openSection("Professional Summary");
            stack[stack.length - 1]?.items.push(item);
        }
    };

    for (const raw of lines) {
        const line = raw.trim();
        if (!line || /^=+$/.test(line) || /^-+$/.test(line))
            continue;

        if (mode === "start") {
            if (line.startsWith("# ") && !name) {
                name = line.slice(2).trim();
                continue;
            }
            if (!name && !isHeadingLine(line) && line.length < 80) {
                name = line.replace(/^=+$/, "").trim();
                continue;
            }
            if (/^##\s*Target:/i.test(line) || /^Position sought:/i.test(line) || / @ /.test(line)) {
                subtitle = line
                    .replace(/^##\s*Target:\s*/i, "")
                    .replace(/^Position sought:\s*/i, "")
                    .trim();
                continue;
            }
            if (isHeadingLine(line)) {
                openSection(line);
                continue;
            }
        }

        if (mode === "contact" || /^##\s*Contact/i.test(line) || /^CONTACT$/i.test(line)) {
            if (/^##\s*Contact/i.test(line) || /^CONTACT$/i.test(line)) {
                mode = "contact";
                continue;
            }
            if (isHeadingLine(line) && !/^contact$/i.test(stripHeadingMarks(line))) {
                openSection(line);
                continue;
            }
            for (const part of line.replace(/^[-*]\s*/, "").split("|")) {
                const p = part.trim();
                if (p && !contact.includes(p))
                    contact.push(p);
            }
            continue;
        }

        if (isHeadingLine(line)) {
            openSection(line);
            continue;
        }

        const item = stripHeadingMarks(line);
        if (!item)
            continue;
        addItem(item);
    }
    closeSection();

    return {
        name: name || "Candidate",
        subtitle,
        contact,
        sections,
    };
}

export function escapeHtml(value: string): string {
    return value
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

export function cvDocumentToHtml(text: string, variant = "modern"): string {
    const model = parseCvDocument(text);
    const sections = model.sections
        .map((section) => {
            const heading = `<h2>${escapeHtml(section.heading)}</h2>`;
            if (section.kind === "skills") {
                if (section.items.some((item) => item.includes(":"))) {
                    const lis = section.items.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
                    return `<section>${heading}<ul class="skills">${lis}</ul></section>`;
                }
                return `<section>${heading}<p class="skills">${escapeHtml(section.items.join(" · "))}</p></section>`;
            }
            if (section.kind === "summary" || section.kind === "prose") {
                const paras = section.items.map((item) => `<p>${escapeHtml(item)}</p>`).join("");
                return `<section>${heading}${paras}</section>`;
            }
            const lis = section.items.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
            return `<section>${heading}<ul>${lis}</ul></section>`;
        })
        .join("");
    const contact = model.contact.length
        ? `<p class="contact">${escapeHtml(model.contact.join(" · "))}</p>`
        : "";
    const subtitle = model.subtitle ? `<p class="role">${escapeHtml(model.subtitle)}</p>` : "";
    return `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>${escapeHtml(model.name)}</title>
<style>
@page{size:A4;margin:16mm}
body{margin:0;color:#1c2b4a;font-family:Palatino,"Palatino Linotype",Georgia,serif}
article{padding:12mm 14mm;border-left:6px solid #b08d57}
h1{font-size:26pt;font-weight:600;margin:0 0 4px}
.role,.contact{font-family:Helvetica,Arial,sans-serif;color:#4a5568}
.role{font-size:11pt;margin:0 0 8px}
.contact{font-size:9pt;margin:0 0 18px;padding-bottom:12px;border-bottom:1px solid #e4ded4}
h2{font-family:Helvetica,Arial,sans-serif;font-size:10pt;letter-spacing:.14em;text-transform:uppercase;border-bottom:1px solid #b08d57;padding-bottom:3px;margin:16px 0 8px}
p,li{font-size:10.5pt;line-height:1.45;margin:0 0 6px}
ul{margin:0;padding-left:1.1em}
</style></head>
<body><article class="${escapeHtml(variant)}">
<h1>${escapeHtml(model.name)}</h1>${subtitle}${contact}${sections}
</article></body></html>`;
}