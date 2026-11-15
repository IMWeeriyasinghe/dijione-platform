#!/usr/bin/env node
// Builds PDF copies of the end-user manuals from their Markdown source.
// Usage (from the repo root, after `npm ci`):  node docs/end-user/tools/build-pdf.mjs
// Uses only dependencies already in the workspace (marked, puppeteer).
// The Markdown files remain the source of truth; PDFs are generated output.
//
// Layout rules (applied in the browser before printing; source PNGs are never modified):
//  - every screenshot becomes a numbered figure with its alt text as the caption;
//  - all desktop screenshots print at one scale (1440 px = 150 mm), phone
//    captures at phone size, and no figure is taller than MAX_FIG_MM;
//  - two or more screenshots written on adjacent lines are laid out side by side;
//  - a figure is kept on the same page as the instruction directly above it;
//  - only the major sections start on a new page, to avoid half-empty pages;
//  - ```mermaid code blocks are rendered as diagrams with the Mermaid library
//    already in the workspace (node_modules/mermaid). A diagram that fails to
//    parse stops the build, so a broken diagram never reaches a PDF.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..");
const require = createRequire(path.resolve(root, "../../package.json"));
const { marked } = require("marked");
const puppeteer = require("puppeteer");

const MANUALS = [
  ["00-dijione-platform", "DijiOne Platform"],
  ["01-dijitalentflow", "DijiTalentFlow"],
  ["02-diji-birthday", "DIJI Birthday"],
  ["03-diji-on-site", "Diji On-site"],
  ["04-diji-at-work", "DijiAtWork"],
];
// Sections that always start on a new page (the others follow on).
const NEW_PAGE_SECTIONS = ["f-role-specific-operating-guides"];
const pdfName = (dir) => `${dir}-user-manual.pdf`;
const MERMAID_JS = pathToFileURL(path.dirname(require.resolve("mermaid/package.json")) + "/dist/mermaid.min.js").href;

const CSS = `
@page { size: A4; margin: 20mm 18mm 20mm 18mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #24140f; font-size: 10pt; line-height: 1.45; margin: 0; orphans: 3; widows: 3; }
p { margin: 0 0 6pt; }
ul, ol { margin: 0 0 6pt; padding-left: 16pt; }
li { margin: 0 0 3pt; }
li > p { margin: 0 0 3pt; }
strong { color: #24140f; font-weight: 600; }
hr { display: none; }
body > h1:first-of-type { display: none; }
h2 { color: #8f2417; font-size: 17pt; font-weight: 600; margin: 20pt 0 8pt; padding-bottom: 4pt; border-bottom: 2px solid #f26a1b; break-after: avoid; }
h2.newpage { break-before: page; margin-top: 0; }
h3 { color: #aa2f1d; font-size: 12pt; font-weight: 600; margin: 14pt 0 5pt; break-after: avoid; }
h2 + h3 { margin-top: 6pt; }
h3.wf { border-left: 3px solid #f26a1b; padding-left: 7pt; }
a { color: #c9431d; text-decoration: none; }
code { font-family: Menlo, Consolas, monospace; background: #fff3e6; padding: 0 2pt; border-radius: 2pt; font-size: 8.5pt; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 8pt; font-size: 8.8pt; line-height: 1.35; }
thead { display: table-header-group; }
th, td { border: 0.6pt solid #e3cfc4; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #fbeee2; font-weight: 600; color: #5a2a1c; }
tr { break-inside: avoid; }
td:first-child { font-weight: 500; }
table.meta td:first-child { width: 28%; background: #fffaf4; color: #76584c; }
blockquote { border-left: 3px solid #f59e0b; background: #fff8ef; margin: 6pt 0 8pt; padding: 5pt 9pt; break-inside: avoid; }
blockquote p { margin: 0 0 3pt; }
blockquote p:last-child { margin: 0; }
figure.shot { margin: 6pt auto 10pt; break-inside: avoid; text-align: center; }
figure.shot img { display: block; margin: 0 auto; border: 0.6pt solid #e3cfc4; border-radius: 3pt; }
figure.shot figcaption { font-size: 8pt; color: #76584c; margin-top: 3pt; font-style: italic; }
.pair { display: flex; gap: 5mm; justify-content: center; align-items: flex-start; margin: 6pt 0 10pt; break-inside: avoid; }
.pair figure.shot { margin: 0; flex: 1 1 0; }
.pair figure.shot img { max-width: 100%; height: auto !important; }
.keep { break-inside: avoid; }
li .keep, li figure.shot { margin-left: 0; }
.cover { height: 247mm; display: flex; flex-direction: column; justify-content: center; break-after: page; border-left: 6px solid #f26a1b; padding-left: 14mm; }
.cover .brand { color: #c9431d; letter-spacing: .14em; text-transform: uppercase; font-size: 9.5pt; font-weight: 600; }
.cover h1 { font-size: 34pt; color: #8f2417; margin: 6pt 0 2pt; font-weight: 600; }
.cover .sub { font-size: 16pt; color: #aa2f1d; }
.cover .meta { color: #76584c; margin-top: 22pt; font-size: 9.5pt; line-height: 1.6; }
.intro { font-size: 10.5pt; }
figure.diagram { margin: 8pt auto 6pt; break-inside: avoid; text-align: center; }
figure.diagram svg { max-width: 100%; height: auto; }
figure.diagram figcaption { font-size: 8pt; color: #76584c; margin-top: 3pt; font-style: italic; }
figure.diagram + p { break-before: avoid; }
p.subhead { font-weight: 600; color: #5a2a1c; margin: 9pt 0 4pt; break-after: avoid; }
p.leadin, li > p:has(+ ul), li > p:has(+ ol) { break-after: avoid; }
table.meta { break-after: avoid; break-inside: avoid; }
blockquote { break-before: avoid; }
`;

function render(dir, title) {
  const mdPath = path.join(root, dir, "user-manual.md");
  let md = fs.readFileSync(mdPath, "utf8");
  // cross-manual links -> sibling PDFs; other repo docs -> plain text reference
  md = md.replace(/\]\(\.\.\/(0\d-[a-z-]+)\/user-manual\.md(#[^)]*)?\)/g, (_, d) => `](${pdfName(d)})`);
  md = md.replace(/\[([^\]]+)\]\(\.\.\/(shared|validation)\/([^)#]+)(#[^)]*)?\)/g, (_, t, a, b) => `${t} (docs/end-user/${a}/${b})`);
  md = md.replace(/\[([^\]]+)\]\(\.\.\/README\.md\)/g, (_, t) => `${t} (docs/end-user/README.md)`);
  marked.setOptions({ headerIds: true, headerPrefix: "", mangle: false, gfm: true });
  const body = marked.parse(md);
  // Cover metadata comes from the manual's own "K. Document information" table.
  const field = (name) => (md.match(new RegExp(`\\| ${name} \\| (.*) \\|`)) || [, ""])[1].replace(/`/g, "");
  const cover = `<section class="cover"><div class="brand">DijiOne · by Dijital Team</div><h1>${title}</h1>
    <div class="sub">User Manual</div>
    <div class="meta">Version ${field("Document version")} · ${field("Publication date")}<br>${field("Application version")}<br>${field("Release reference")}</div></section>`;
  const base = pathToFileURL(path.join(root, dir) + "/").href;
  return {
    html: `<!doctype html><html><head><meta charset="utf-8"><base href="${base}"><title>${title} — User Manual</title><style>${CSS}</style><script src="${MERMAID_JS}"></script></head><body>${cover}${body}</body></html>`,
    version: field("Document version"),
  };
}

const out = path.join(root, "pdf");
fs.mkdirSync(out, { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ["--no-sandbox", "--allow-file-access-from-files"] });
for (const [dir, title] of MANUALS) {
  const { html, version } = render(dir, title);
  const tmp = path.join(root, dir, ".print.html");
  fs.writeFileSync(tmp, html);
  const page = await browser.newPage();
  await page.goto(pathToFileURL(tmp).href, { waitUntil: "networkidle0" });
  await page.evaluate(async (newPageSections) => {
    const MM = 96 / 25.4;              // CSS px per mm
    const SCALE = 150 / 1440;          // mm per screenshot pixel (desktop)
    const MAX_FIG_MM = 125, MAX_W_MM = 160, PHONE_W_MM = 58;
    await Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((r) => { i.onload = i.onerror = r; }))));

    for (const h of document.querySelectorAll("h3")) if (/^e\d+-/.test(h.id)) h.classList.add("wf");
    for (const h of document.querySelectorAll("h2")) if (newPageSections.includes(h.id)) h.classList.add("newpage");
    // The first paragraph after the title is the manual's one-line introduction.
    const firstP = document.querySelector("body > p"); if (firstP) firstP.classList.add("intro");
    // Key/value tables with an empty header row (| | |) are "meta" tables.
    for (const t of document.querySelectorAll("table")) {
      const ths = [...t.querySelectorAll("thead th")];
      if (ths.length === 2 && ths.every((th) => !th.textContent.trim())) { t.classList.add("meta"); t.querySelector("thead").remove(); }
    }

    // Bold-only paragraphs act as sub-headings; short lines ending in ":" lead into what follows.
    for (const p of document.querySelectorAll("p")) {
      const t = p.textContent.trim();
      if (p.children.length === 1 && p.firstElementChild.tagName === "STRONG" && p.firstElementChild.textContent.trim() === t) p.classList.add("subhead");
      else if (t.endsWith(":") && t.length < 220) p.classList.add("leadin");
    }
    // A workflow heading always stays with its summary table.
    for (const h of document.querySelectorAll("h3.wf")) {
      const t = h.nextElementSibling;
      if (t && t.tagName === "TABLE") { const k = document.createElement("div"); k.className = "keep"; h.before(k); k.append(h, t); }
    }

    // Mermaid diagrams: render, then caption with the diagram's own title.
    mermaid.initialize({
      startOnLoad: false, theme: "base", securityLevel: "strict",
      flowchart: { htmlLabels: false, curve: "basis", useMaxWidth: true, wrappingWidth: 180 },
      state: { useMaxWidth: true },
      themeVariables: {
        fontFamily: "Helvetica Neue, Helvetica, Arial, sans-serif", fontSize: "13px",
        primaryColor: "#fff8ef", primaryBorderColor: "#c9431d", primaryTextColor: "#24140f",
        lineColor: "#8a6a5c", secondaryColor: "#fde3cf", tertiaryColor: "#ffffff",
        noteBkgColor: "#fffbe6", noteBorderColor: "#c78300", titleColor: "#8f2417",
      },
    });
    let d = 0;
    for (const code of [...document.querySelectorAll("pre > code.language-mermaid")]) {
      const src = code.textContent;
      const title = (src.match(/^\s*title:\s*(.+)$/m) || [, "Diagram"])[1].trim();
      try { await mermaid.parse(src); } catch (e) { throw new Error(`Mermaid diagram "${title}" does not parse: ${e.message || e}`); }
      const { svg } = await mermaid.render(`mmd${++d}`, src.replace(/^---[\s\S]*?---\s*/, ""));
      const f = document.createElement("figure"); f.className = "diagram";
      f.innerHTML = svg;
      const el = f.querySelector("svg");
      const vb = el.viewBox.baseVal;
      // Print at a readable, consistent size: at most 160 mm wide and 135 mm tall.
      let wmm = Math.min(160, vb.width * 0.22), hmm = wmm * vb.height / vb.width;
      if (hmm > 135) { wmm *= 135 / hmm; hmm = 135; }
      el.style.width = `${wmm * MM}px`; el.style.height = `${hmm * MM}px`; el.style.maxWidth = "100%";
      const c = document.createElement("figcaption"); c.textContent = `Diagram ${d}. ${title}`;
      f.append(c);
      code.parentElement.replaceWith(f);
    }

    let n = 0;
    const figure = (img) => {
      const w = img.naturalWidth, h = img.naturalHeight;
      let wmm = w < 600 && h / w > 1.5 ? PHONE_W_MM : Math.min(w * SCALE, MAX_W_MM);
      let hmm = wmm * h / w;
      if (hmm > MAX_FIG_MM) { wmm = wmm * MAX_FIG_MM / hmm; hmm = MAX_FIG_MM; }
      img.style.width = `${wmm * MM}px`; img.style.height = `${hmm * MM}px`;
      img.removeAttribute("title");
      const f = document.createElement("figure"); f.className = "shot";
      f.style.width = `${wmm * MM}px`;
      const c = document.createElement("figcaption"); c.textContent = `Figure ${++n}. ${img.alt}`;
      f.append(img, c);
      return f;
    };
    // Paragraphs that contain only images become one figure, or a side-by-side pair/row.
    for (const p of [...document.querySelectorAll("p")]) {
      const imgs = [...p.querySelectorAll("img")];
      if (!imgs.length || p.textContent.trim()) continue;
      const figs = imgs.map(figure);
      if (figs.length === 1) { p.replaceWith(figs[0]); continue; }
      // Lay out in rows of two; each figure shares the row width.
      const frag = document.createDocumentFragment();
      for (let i = 0; i < figs.length; i += 2) {
        const row = document.createElement("div"); row.className = "pair";
        for (const f of figs.slice(i, i + 2)) { f.style.width = ""; row.append(f); }
        frag.append(row);
      }
      p.replaceWith(frag);
    }
    // Keep each figure on the same page as the short instruction directly above it.
    for (const f of [...document.querySelectorAll("figure.shot:not(.pair figure), .pair")]) {
      if (f.parentElement.classList.contains("keep")) continue;
      const prev = f.previousElementSibling;
      if (!prev || !["P", "UL", "OL", "H3", "H4", "TABLE", "BLOCKQUOTE"].includes(prev.tagName)) continue;
      if (prev.getBoundingClientRect().height > 70 * MM) continue;
      const k = document.createElement("div"); k.className = "keep";
      prev.before(k); k.append(prev, f);
      // A heading directly above the pair belongs with it too.
      const pp = k.previousElementSibling;
      if (pp && /^H[34]$/.test(pp.tagName)) k.prepend(pp);
    }
  }, NEW_PAGE_SECTIONS);
  await page.pdf({
    path: path.join(out, pdfName(dir)), format: "A4", printBackground: true, outline: true, tagged: true,
    displayHeaderFooter: true,
    headerTemplate: `<div style="font-family:Helvetica,Arial,sans-serif;font-size:7pt;color:#76584c;width:100%;padding:0 18mm;display:flex;justify-content:space-between;"><span>${title} — User Manual</span><span>DijiOne</span></div>`,
    footerTemplate: `<div style="font-family:Helvetica,Arial,sans-serif;font-size:7pt;color:#76584c;width:100%;padding:0 18mm;display:flex;justify-content:space-between;"><span>Version ${version} · by Dijital Team</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`,
    margin: { top: "20mm", bottom: "20mm", left: "18mm", right: "18mm" },
  });
  await page.close();
  fs.unlinkSync(tmp);
  console.log("built", pdfName(dir));
}
await browser.close();
