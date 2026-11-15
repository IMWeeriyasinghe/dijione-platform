#!/usr/bin/env node
// Builds PDF copies of the end-user manuals from their Markdown source.
// Usage (from the repo root, after `npm ci`):  node docs/end-user/tools/build-pdf.mjs
// Uses only dependencies already in the workspace (marked, puppeteer).
// The Markdown files remain the source of truth; PDFs are generated output.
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
const pdfName = (dir) => `${dir}-user-manual.pdf`;

const CSS = `
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
* { box-sizing: border-box; }
body { font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: #24140f; font-size: 10.5pt; line-height: 1.5; }
h1 { color: #8f2417; font-size: 24pt; margin: 0 0 6pt; }
h2 { color: #aa2f1d; font-size: 16pt; border-bottom: 2px solid #f26a1b; padding-bottom: 3pt; margin-top: 22pt; page-break-before: always; }
h2#contents { page-break-before: avoid; }
h3 { color: #c9431d; font-size: 12.5pt; margin-top: 16pt; page-break-after: avoid; }
a { color: #c9431d; text-decoration: none; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9pt; page-break-inside: auto; }
th, td { border: 1px solid #eadbd3; padding: 4pt 6pt; text-align: left; vertical-align: top; }
th { background: #fff8ef; }
tr { page-break-inside: avoid; }
code { background: #fff8ef; padding: 0 3px; border-radius: 3px; font-size: 9pt; }
blockquote { border-left: 4px solid #f59e0b; background: #fff8ef; margin: 8pt 0; padding: 6pt 10pt; }
img { display: block; max-width: 100%; max-height: 225mm; object-fit: contain; margin: 8pt auto; border: 1px solid #eadbd3; border-radius: 4px; page-break-inside: avoid; }
img.phone { max-width: 85mm; max-height: 185mm; }
.slices { margin: 8pt 0; }
.slices canvas { display: block; width: 100%; height: auto; border: 1px solid #eadbd3; border-top-style: dashed; page-break-inside: avoid; margin: 0 0 4pt; }
.slices canvas:first-child { border-top-style: solid; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }
.cover .brand { color: #c9431d; letter-spacing: .12em; text-transform: uppercase; font-size: 10pt; }
.cover h1 { font-size: 32pt; }
.cover .meta { color: #76584c; margin-top: 18pt; }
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
  const cover = `<section class="cover"><div class="brand">Dijital Team · DijiOne</div><h1>${title}</h1>
    <div style="font-size:16pt;color:#aa2f1d">User Manual</div>
    <div class="meta">Version ${field("Document version")} · ${field("Publication date")}<br>${field("Application version")}<br>${field("Release reference")}</div></section>`;
  const base = pathToFileURL(path.join(root, dir) + "/").href;
  return `<!doctype html><html><head><meta charset="utf-8"><base href="${base}"><title>${title} — User Manual</title><style>${CSS}</style></head><body>${cover}${body}</body></html>`;
}

const out = path.join(root, "pdf");
fs.mkdirSync(out, { recursive: true });
const browser = await puppeteer.launch({ headless: true, args: ["--no-sandbox", "--allow-file-access-from-files"] });
for (const [dir, title] of MANUALS) {
  const html = render(dir, title);
  const tmp = path.join(root, dir, ".print.html");
  fs.writeFileSync(tmp, html);
  const page = await browser.newPage();
  await page.goto(pathToFileURL(tmp).href, { waitUntil: "networkidle0" });
  // Readability: narrow (phone) captures are shown at phone size; very tall
  // full-page captures are split into page-width slices instead of being
  // shrunk to fit one page. The source PNGs are not modified.
  await page.evaluate(async () => {
    await Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((r) => { i.onload = i.onerror = r; }))));
    for (const img of [...document.images]) {
      const w = img.naturalWidth, h = img.naturalHeight;
      if (!w || !h) continue;
      if (w < 600) { img.classList.add("phone"); continue; }
      const ratio = h / w;
      if (ratio <= 1.3) continue;
      const sliceH = Math.round(w * 1.05);
      const wrap = document.createElement("div");
      wrap.className = "slices";
      for (let y = 0; y < h; y += sliceH) {
        const hh = Math.min(sliceH, h - y);
        if (hh < 40) break;
        const c = document.createElement("canvas");
        c.width = w; c.height = hh;
        c.getContext("2d").drawImage(img, 0, y, w, hh, 0, 0, w, hh);
        c.setAttribute("aria-label", `${img.alt} (part ${Math.floor(y / sliceH) + 1})`);
        wrap.appendChild(c);
      }
      img.replaceWith(wrap);
    }
  });
  await page.pdf({
    path: path.join(out, pdfName(dir)), format: "A4", printBackground: true, outline: true, tagged: true,
    displayHeaderFooter: true,
    headerTemplate: `<div style="font-family:Helvetica,Arial,sans-serif;font-size:7pt;color:#76584c;width:100%;padding:0 16mm;">${title} — User Manual</div>`,
    footerTemplate: `<div style="font-family:Helvetica,Arial,sans-serif;font-size:7pt;color:#76584c;width:100%;padding:0 16mm;display:flex;justify-content:space-between;"><span>DijiOne · by Dijital Team</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`,
    margin: { top: "18mm", bottom: "20mm", left: "16mm", right: "16mm" },
  });
  await page.close();
  fs.unlinkSync(tmp);
  console.log("built", pdfName(dir));
}
await browser.close();
