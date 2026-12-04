import { PDFDocument, StandardFonts, rgb, type PDFFont, type PDFPage } from "pdf-lib";
import JSZip from "jszip";
import { cvDocumentToHtml, parseCvDocument } from "./cv-document.js";

const WINANSI_REPLACEMENTS: Record<string, string> = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201A": "'",
    "\u201B": "'",
    "\u201C": '"',
    "\u201D": '"',
    "\u201E": '"',
    "\u201F": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
    "\u2022": "-",
    "\u25CF": "-",
    "\u25AA": "-",
    "\u25AB": "-",
    "\u25E6": "-",
    "\u00B7": "-",
    "\u2023": "-",
    "\u2043": "-",
    "\u2026": "...",
    "\u2192": "->",
    "\u2190": "<-",
    "\u21D2": "=>",
    "\u21D0": "<=",
    "\u2713": "[x]",
    "\u2714": "[x]",
    "\u2717": "[ ]",
    "\u2718": "[ ]",
    "\u00A0": " ",
    "\u2007": " ",
    "\u202F": " ",
    "\u200B": "",
    "\u200C": "",
    "\u200D": "",
    "\uFEFF": "",
    "\u00AD": "-",
};
export function sanitizeForWinAnsi(text: string): string {
    let out = "";
    for (const ch of text) {
        const mapped = WINANSI_REPLACEMENTS[ch];
        if (mapped !== undefined) {
            out += mapped;
            continue;
        }
        const code = ch.codePointAt(0) ?? 0;
        if (code === 0x0a) {
            out += "\n";
        }
        else if (code === 0x09) {
            out += " ";
        }
        else if ((code >= 0x20 && code <= 0x7e) || (code >= 0xa0 && code <= 0xff)) {
            out += ch;
        }
        else if (code >= 0x20) {
            out += "-";
        }
    }
    return out;
}

const INK = rgb(0.11, 0.17, 0.29);
const SLATE = rgb(0.29, 0.33, 0.41);
const BRONZE = rgb(0.69, 0.55, 0.34);
const RULE = rgb(0.89, 0.87, 0.83);

function wrapLines(text: string, font: PDFFont, size: number, maxWidth: number): string[] {
    const words = sanitizeForWinAnsi(text).split(/\s+/).filter(Boolean);
    const lines: string[] = [];
    let current = "";
    for (const word of words) {
        const next = current ? `${current} ${word}` : word;
        if (font.widthOfTextAtSize(next, size) <= maxWidth) {
            current = next;
        }
        else {
            if (current)
                lines.push(current);
            current = word;
        }
    }
    if (current)
        lines.push(current);
    return lines.length > 0 ? lines : [" "];
}

type Layout = {
    page: PDFPage;
    width: number;
    height: number;
    y: number;
    margin: number;
};

function ensureSpace(doc: PDFDocument, layout: Layout, need: number): void {
    if (layout.y - need >= layout.margin)
        return;
    layout.page = doc.addPage();
    const size = layout.page.getSize();
    layout.width = size.width;
    layout.height = size.height;
    layout.y = layout.height - layout.margin;
    layout.page.drawRectangle({
        x: 0,
        y: 0,
        width: 8,
        height: layout.height,
        color: BRONZE,
    });
}

async function drawStructuredCv(doc: PDFDocument, body: string, variant: string): Promise<void> {
    const model = parseCvDocument(body);
    const serif = await doc.embedFont(variant === "classic" ? StandardFonts.TimesRoman : StandardFonts.Helvetica);
    const serifBold = await doc.embedFont(variant === "classic" ? StandardFonts.TimesRomanBold : StandardFonts.HelveticaBold);
    const sans = await doc.embedFont(StandardFonts.Helvetica);
    const page = doc.addPage();
    const { width, height } = page.getSize();
    const margin = 48;
    const layout: Layout = { page, width, height, y: height - 42, margin };
    layout.page.drawRectangle({
        x: 0,
        y: 0,
        width: 8,
        height,
        color: BRONZE,
    });
    const contentX = margin + 6;
    const maxWidth = width - contentX - margin;

    const drawText = (text: string, opts: {
        font: PDFFont;
        size: number;
        color?: ReturnType<typeof rgb>;
        gap?: number;
    }) => {
        const lines = wrapLines(text, opts.font, opts.size, maxWidth);
        for (const line of lines) {
            ensureSpace(doc, layout, opts.size + 4);
            layout.page.drawText(line, {
                x: contentX,
                y: layout.y,
                size: opts.size,
                font: opts.font,
                color: opts.color ?? INK,
            });
            layout.y -= opts.size + (opts.gap ?? 3);
        }
    };

    drawText(model.name, { font: serifBold, size: 22, gap: 6 });
    if (model.subtitle)
        drawText(model.subtitle, { font: sans, size: 10, color: SLATE, gap: 4 });
    if (model.contact.length > 0)
        drawText(model.contact.join("  |  "), { font: sans, size: 9, color: SLATE, gap: 8 });
    ensureSpace(doc, layout, 10);
    layout.page.drawLine({
        start: { x: contentX, y: layout.y },
        end: { x: contentX + maxWidth, y: layout.y },
        thickness: 0.6,
        color: RULE,
    });
    layout.y -= 16;

    for (const section of model.sections) {
        ensureSpace(doc, layout, 28);
        drawText(section.heading.toUpperCase(), { font: sans, size: 9, gap: 3 });
        layout.page.drawLine({
            start: { x: contentX, y: layout.y + 6 },
            end: { x: contentX + 120, y: layout.y + 6 },
            thickness: 0.8,
            color: BRONZE,
        });
        layout.y -= 4;
        if (section.kind === "skills") {
            drawText(section.items.join("  ·  "), { font: sans, size: 10, color: INK, gap: 8 });
            continue;
        }
        if (section.kind === "summary" || section.kind === "prose") {
            for (const item of section.items)
                drawText(item, { font: serif, size: 10.5, gap: 8 });
            continue;
        }
        for (const item of section.items) {
            const bullet = `- ${item}`;
            drawText(bullet, { font: serif, size: 10.5, gap: 6 });
        }
        layout.y -= 6;
    }
}

async function drawLetter(doc: PDFDocument, title: string, body: string): Promise<void> {
    const font = await doc.embedFont(StandardFonts.TimesRoman);
    const bold = await doc.embedFont(StandardFonts.TimesRomanBold);
    let page = doc.addPage();
    let { width, height } = page.getSize();
    const margin = 56;
    let y = height - margin;
    const maxWidth = width - margin * 2;
    const write = (text: string, size: number, useBold = false) => {
        const f = useBold ? bold : font;
        for (const line of wrapLines(text, f, size, maxWidth)) {
            if (y < margin + size + 4) {
                page = doc.addPage();
                ({ width, height } = page.getSize());
                y = height - margin;
            }
            page.drawText(line, { x: margin, y, size, font: f, color: INK });
            y -= size + 4;
        }
    };
    write(sanitizeForWinAnsi(title), 14, true);
    y -= 10;
    for (const para of body.replace(/\r/g, "").split(/\n{2,}/)) {
        const clean = para.trim();
        if (!clean) {
            y -= 8;
            continue;
        }
        write(clean, 11);
        y -= 8;
    }
}

export type AtsPdfOptions = {
    variant?: "modern" | "classic" | "minimal" | string;
};

export async function textToAtsPdf(title: string, body: string, options?: AtsPdfOptions): Promise<Uint8Array> {
    const doc = await PDFDocument.create();
    const isLetter = /cover letter/i.test(title) || /^\s*(dear |to the hiring|hello )/i.test(body);
    if (isLetter)
        await drawLetter(doc, title, body);
    else
        await drawStructuredCv(doc, body, options?.variant ?? "modern");
    return doc.save();
}

export async function buildApplicationZip(params: {
    cvText: string;
    clText: string;
    metadata: Record<string, unknown>;
}): Promise<Buffer> {
    const zip = new JSZip();
    const variant = String(params.metadata.cvTemplate ?? "modern");
    const cvPdf = await textToAtsPdf("Tailored CV", params.cvText, { variant });
    const clPdf = await textToAtsPdf("Cover Letter", params.clText, { variant });
    zip.file("tailored-cv.pdf", cvPdf);
    zip.file("cover-letter.pdf", clPdf);
    zip.file("tailored-cv.md", params.cvText);
    zip.file("cover-letter.md", params.clText);
    zip.file("tailored-cv.html", cvDocumentToHtml(params.cvText, variant));
    zip.file("metadata.json", JSON.stringify(params.metadata, null, 2));
    const out = await zip.generateAsync({ type: "nodebuffer" });
    return out;
}