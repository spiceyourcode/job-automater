"use client";

import { escapeHtml, parseCvDocument, type CvDocumentModel } from "@/lib/cv-document";

type Variant = "modern" | "classic" | "minimal";

type Props = {
    text: string;
    variant?: Variant;
    kind?: "cv" | "letter";
    className?: string;
};

function LetterView({ text, variant }: { text: string; variant: Variant }) {
    const paras = text
        .replace(/\r/g, "")
        .split(/\n{2,}/)
        .map((p) => p.trim())
        .filter(Boolean);
    return (
        <article className={`cv-sheet cv-sheet--${variant} cv-sheet--letter`}>
            {paras.map((p, i) => (
                <p key={i} className="cv-letter-p">
                    {p}
                </p>
            ))}
        </article>
    );
}

function CvView({ model, variant }: { model: CvDocumentModel; variant: Variant }) {
    return (
        <article className={`cv-sheet cv-sheet--${variant}`}>
            <header className="cv-masthead">
                <h1 className="cv-name">{model.name}</h1>
                {model.subtitle ? <p className="cv-role">{model.subtitle}</p> : null}
                {model.contact.length > 0 ? (
                    <p className="cv-contact">{model.contact.join("  ·  ")}</p>
                ) : null}
            </header>
            {model.sections.map((section) => (
                <section key={section.heading} className="cv-block">
                    <h2 className="cv-h">{section.heading}</h2>
                    {section.kind === "skills" ? (
                        section.items.some((item) => item.includes(":")) ? (
                            <ul className="cv-list cv-skills-list">
                                {section.items.map((item, i) => (
                                    <li key={i}>{item}</li>
                                ))}
                            </ul>
                        ) : (
                            <p className="cv-skills">{section.items.join("  ·  ")}</p>
                        )
                    ) : section.kind === "summary" || section.kind === "prose" ? (
                        section.items.map((item, i) => (
                            <p key={i} className="cv-prose">
                                {item}
                            </p>
                        ))
                    ) : (
                        <ul className="cv-list">
                            {section.items.map((item, i) => (
                                <li key={i}>{item}</li>
                            ))}
                        </ul>
                    )}
                </section>
            ))}
        </article>
    );
}

export function CvDocumentPreview({ text, variant = "modern", kind = "cv", className }: Props) {
    if (kind === "letter")
        return (
            <div className={className}>
                <LetterView text={text} variant={variant} />
            </div>
        );
    const model = parseCvDocument(text);
    return (
        <div className={className}>
            <CvView model={model} variant={variant} />
        </div>
    );
}

/** Self-contained HTML for ZIP / print-to-PDF (semantic, selectable text). */
export function cvDocumentToHtml(text: string, variant: Variant = "modern"): string {
    const model = parseCvDocument(text);
    const sections = model.sections
        .map((section) => {
            const heading = `<h2>${escapeHtml(section.heading)}</h2>`;
            if (section.kind === "skills") {
                if (section.items.some((item) => item.includes(":"))) {
                    const lis = section.items
                        .map((item) => `<li>${escapeHtml(item)}</li>`)
                        .join("");
                    return `<section>${heading}<ul class="skills">${lis}</ul></section>`;
                }
                return `<section>${heading}<p class="skills">${escapeHtml(section.items.join(" · "))}</p></section>`;
            }
            if (section.kind === "summary" || section.kind === "prose") {
                const paras = section.items
                    .map((item) => `<p>${escapeHtml(item)}</p>`)
                    .join("");
                return `<section>${heading}${paras}</section>`;
            }
            const lis = section.items
                .map((item) => `<li>${escapeHtml(item)}</li>`)
                .join("");
            return `<section>${heading}<ul>${lis}</ul></section>`;
        })
        .join("");
    const contact = model.contact.length
        ? `<p class="contact">${escapeHtml(model.contact.join(" · "))}</p>`
        : "";
    const subtitle = model.subtitle
        ? `<p class="role">${escapeHtml(model.subtitle)}</p>`
        : "";
    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>${escapeHtml(model.name)}</title>
<style>
  @page { size: A4; margin: 16mm 16mm 16mm 16mm; }
  * { box-sizing: border-box; }
  body { margin: 0; background: #fff; color: #1c2b4a; font-family: Palatino, "Palatino Linotype", "Iowan Old Style", Georgia, serif; }
  article { max-width: 210mm; margin: 0 auto; padding: 12mm 14mm; border-left: 6px solid #b08d57; }
  h1 { font-size: 26pt; font-weight: 600; letter-spacing: 0.02em; margin: 0 0 4px; }
  .role { margin: 0 0 8px; font-size: 11pt; color: #4a5568; font-family: Helvetica, Arial, sans-serif; }
  .contact { margin: 0 0 18px; padding-bottom: 12px; border-bottom: 1px solid #e4ded4; font-size: 9pt; color: #4a5568; font-family: Helvetica, Arial, sans-serif; }
  h2 { font-size: 10pt; letter-spacing: 0.14em; text-transform: uppercase; color: #1c2b4a; border-bottom: 1px solid #b08d57; padding-bottom: 3px; margin: 16px 0 8px; font-family: Helvetica, Arial, sans-serif; font-weight: 600; }
  p, li { font-size: 10.5pt; line-height: 1.45; margin: 0 0 6px; }
  ul { margin: 0; padding-left: 1.1em; }
  li { margin-bottom: 5px; }
  .skills { font-family: Helvetica, Arial, sans-serif; font-size: 9.5pt; color: #243044; }
  @media print { body { background: #fff; } article { border-left-width: 5px; } }
</style>
</head>
<body>
<article class="${escapeHtml(variant)}">
  <h1>${escapeHtml(model.name)}</h1>
  ${subtitle}
  ${contact}
  ${sections}
</article>
</body>
</html>`;
}