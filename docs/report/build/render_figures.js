// Run build/draw_figures.py first: it writes the box-and-arrow figures to figures/src/*.svg.
// Renders every ```mermaid block in the report chapters to figures/figN.png,
// where N is the number in the "Figure N:" caption that follows the block.
// Uses the installed Microsoft Edge (set EDGE_PATH to override).
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const REPORT = path.resolve(__dirname, "..");
const OUT = path.join(REPORT, "figures");
const TMP = path.join(__dirname, ".tmp");
const EDGE = process.env.EDGE_PATH ||
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";

fs.mkdirSync(OUT, { recursive: true });
fs.mkdirSync(TMP, { recursive: true });
fs.writeFileSync(path.join(TMP, "puppeteer.json"), JSON.stringify({ executablePath: EDGE }));
fs.writeFileSync(path.join(TMP, "config.json"), JSON.stringify({
  theme: "base",
  themeVariables: {
    fontFamily: "Arial", fontSize: "18px", primaryColor: "#EFF6FF", primaryBorderColor: "#1D4ED8",
    primaryTextColor: "#0F172A", lineColor: "#1F2937", attributeBackgroundColorOdd: "#FFFFFF",
    attributeBackgroundColorEven: "#F1F5F9",
  },
  flowchart: { htmlLabels: true, curve: "basis" },
}));

const mmdc = path.join(__dirname, "node_modules", ".bin",
  process.platform === "win32" ? "mmdc.cmd" : "mmdc");

// Hand-drawn SVG figures in figures/src/figN.svg are rendered at 3x scale.
async function renderSvgs() {
  const puppeteer = require("puppeteer");
  const dir = path.join(OUT, "src");
  if (!fs.existsSync(dir)) return;
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: true });
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".svg"))) {
    const svg = fs.readFileSync(path.join(dir, f), "utf8");
    const [, w, h] = svg.match(/width="(\d+)" height="(\d+)"/);
    const page = await browser.newPage();
    await page.setViewport({ width: +w, height: +h, deviceScaleFactor: 3 });
    await page.setContent(`<html><body style="margin:0;background:#fff">${svg}</body></html>`);
    const png = path.join(OUT, f.replace(".svg", ".png"));
    await page.screenshot({ path: png, clip: { x: 0, y: 0, width: +w, height: +h } });
    console.log(`figures/src/${f} -> ${path.relative(REPORT, png)}`);
  }
  await browser.close();
}

for (const file of fs.readdirSync(REPORT).filter((f) => /^\d\d-.*\.md$/.test(f)).sort()) {
  const text = fs.readFileSync(path.join(REPORT, file), "utf8");
  const re = /```mermaid\n([\s\S]*?)```[\s\S]*?Figure (\d+):/g;
  let m;
  while ((m = re.exec(text))) {
    const n = m[2];
    const src = path.join(TMP, `fig${n}.mmd`);
    const png = path.join(OUT, `fig${n}.png`);
    fs.writeFileSync(src, m[1]);
    execFileSync(mmdc, ["-i", src, "-o", png, "-s", "3", "-b", "white",
      "-c", path.join(TMP, "config.json"), "-p", path.join(TMP, "puppeteer.json")],
      { stdio: "inherit", shell: process.platform === "win32" });
    console.log(`${file}: Figure ${n} -> ${path.relative(REPORT, png)}`);
  }
}
renderSvgs().catch((e) => { console.error(e); process.exit(1); });
