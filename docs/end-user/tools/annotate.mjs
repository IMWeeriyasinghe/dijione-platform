#!/usr/bin/env node
// Creates annotated copies of genuine screenshots (numbered highlight boxes,
// optional crop) from tools/annotations.json. Originals are never modified;
// output goes to <manual>/screenshots/annotated/<same file name>.
// Usage (from the repo root, after `npm ci`): node docs/end-user/tools/annotate.mjs
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..");
const require = createRequire(path.resolve(root, "../../package.json"));
const puppeteer = require("puppeteer");
const spec = JSON.parse(fs.readFileSync(path.join(here, "annotations.json"), "utf8"));

const browser = await puppeteer.launch({ headless: true });
const page = await browser.newPage();
for (const it of spec.items) {
  const src = path.join(root, it.file);
  const data = "data:image/png;base64," + fs.readFileSync(src).toString("base64");
  const png = await page.evaluate(async (data, crop, boxes) => {
    const img = new Image(); img.src = data; await img.decode();
    const [cx, cy, cw, ch] = crop || [0, 0, img.naturalWidth, img.naturalHeight];
    const c = document.createElement("canvas"); c.width = cw; c.height = ch;
    const g = c.getContext("2d");
    g.drawImage(img, cx, cy, cw, ch, 0, 0, cw, ch);
    const color = "#e8590c";
    boxes.forEach(([x, y, w, h, pos], i) => {
      x -= cx; y -= cy;
      g.lineWidth = 3; g.strokeStyle = color;
      g.beginPath(); g.roundRect(x, y, w, h, 7); g.stroke();
      // Numbered marker beside the box (left if there is room, otherwise right),
      // so it never covers the highlighted control or its label.
      const r = 13;
      let mx, my;
      if (pos === "top") { mx = x + w / 2; my = Math.max(r + 2, y - r - 5); }
      else {
        my = Math.min(Math.max(r + 2, y + h / 2), ch - r - 2);
        mx = x - r - 7 >= r + 2 ? x - r - 7 : Math.min(x + w + r + 7, cw - r - 2);
      }
      g.fillStyle = color; g.beginPath(); g.arc(mx, my, r, 0, Math.PI * 2); g.fill();
      g.lineWidth = 2; g.strokeStyle = "#ffffff"; g.stroke();
      g.fillStyle = "#ffffff"; g.font = "bold 16px Helvetica, Arial, sans-serif";
      g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(String(i + 1), mx, my + 1);
    });
    return c.toDataURL("image/png").split(",")[1];
  }, data, it.crop || null, it.boxes);
  const outDir = path.join(path.dirname(src), "annotated");
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(path.join(outDir, path.basename(src)), Buffer.from(png, "base64"));
  console.log("annotated", path.relative(root, path.join(outDir, path.basename(src))));
}
await browser.close();
