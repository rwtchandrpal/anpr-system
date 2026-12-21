// Builds the formatted Word report (docs/report/Project_Report.docx) from the Markdown chapters,
// following the GBPUAT B.Tech (IT) report standard:
//   - A4, Times New Roman 12 pt, 1.5 line spacing, justified body text;
//   - running header at top right ("Chapter 1", "References", "Appendix A", ...), as in approved reports;
//   - footer with a top border: "DEPARTMENT OF INFORMATION TECHNOLOGY, COLLEGE OF TECHNOLOGY, PANTNAGAR" left, page number right;
//   - cover, certificate and contents unnumbered; front matter in i, ii, ...; chapters from 1;
//   - contents and list of figures use PAGEREF fields (run update_fields.ps1 to fill them).
// Fields not provided yet are left blank (underlined spaces, empty cells or empty boxes);
// [VERIFY ...] editor notes are left out; [PLACEHOLDER ...] notes are kept, highlighted.
const fs = require("fs");
const path = require("path");
const d = require("docx");

const REPORT = path.resolve(__dirname, "..");
const OUT = path.join(REPORT, "Project_Report.docx");
const PAGE_W = 11906, PAGE_H = 16838;
const MARGIN = { top: 1440, bottom: 1440, left: 2160, right: 1440 }; // 1.5" binding edge
const CONTENT_W = PAGE_W - MARGIN.left - MARGIN.right; // 8306 twips
const FONT = { ascii: "Times New Roman", hAnsi: "Times New Roman", cs: "Nirmala UI", eastAsia: "Times New Roman" };
const MONO = "Courier New";
const BLANK = "_______________";

// ---------------------------------------------------------------- Markdown → blocks

function clean(text) {
  return text
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/[ \t]*\*\[VERIFY[^\]]*\]\*/g, "")
    .replace(/[ \t]*\[VERIFY[^\]]*\]/g, "")
    .replace(/^\*\[Page numbers are filled in[^\n]*\n/m, "");
}

function parse(text) {
  const lines = clean(text).split("\n");
  const blocks = [];
  let para = [];
  let align = null;
  const flush = () => {
    if (para.length) blocks.push({ type: "para", text: para.join(" ").replace(/<br\/?> /g, "<br/>"), align });
    para = [];
  };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const t = line.trim();
    let m;
    if (!t) { flush(); continue; }
    if (t === '<div style="page-break-after: always;"></div>') { flush(); blocks.push({ type: "pagebreak" }); continue; }
    if ((m = t.match(/^<div align="right">(.*)<\/div>$/))) { flush(); blocks.push({ type: "chapterlabel", text: m[1] }); continue; }
    if ((m = t.match(/^<div align="center"><b>(.*)<\/b><\/div>$/))) { flush(); blocks.push({ type: "caption", text: m[1] }); continue; }
    if ((m = t.match(/^<div align="(center|right)">$/))) { flush(); align = m[1]; continue; }
    if (t === "</div>") { flush(); align = null; continue; }
    if (t === "---") { flush(); blocks.push({ type: "hr" }); continue; }
    if ((m = t.match(/^```(\w*)$/))) {
      flush();
      const body = [];
      for (i++; i < lines.length && lines[i].trim() !== "```"; i++) body.push(lines[i]);
      blocks.push({ type: "code", lang: m[1], lines: body });
      continue;
    }
    if ((m = t.match(/^!\[[^\]]*\]\(([^)]+)\)$/))) { flush(); blocks.push({ type: "image", src: m[1] }); continue; }
    if (t === "[UNIVERSITY LOGO HERE]") { flush(); blocks.push({ type: "image", src: "figures/logo.png", max: 125 }); continue; }
    if ((m = t.match(/^\[PHOTO: (.+)\]$/))) { flush(); blocks.push({ type: "image", src: m[1], max: 170, after: 360 }); continue; }
    if (t === "[PASSPORT-SIZE PHOTOGRAPH]") { flush(); blocks.push({ type: "box", label: "Photograph", w: 1984, h: 2551 }); continue; }
    if ((m = t.match(/^\*\[PLACEHOLDER: Figure \d+ — (.*)\]\*$/))) {
      flush(); blocks.push({ type: "box", label: `Screenshot: ${m[1].replace(/\.$/, "")}`, w: CONTENT_W - 800, h: 3500 }); continue;
    }
    if ((m = t.match(/^(#{1,3}) (.*)$/))) { flush(); blocks.push({ type: "h", level: m[1].length, text: m[2], align }); continue; }
    if (t.startsWith("|")) {
      flush();
      const rows = [];
      for (; i < lines.length && lines[i].trim().startsWith("|"); i++) {
        const cells = lines[i].trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
        if (cells.every((c) => /^:?-+:?$/.test(c))) continue;
        rows.push(cells);
      }
      i--;
      blocks.push({ type: "table", rows, align });
      continue;
    }
    if ((m = t.match(/^[-*] (.*)$/))) { flush(); blocks.push({ type: "bullet", text: m[1] }); continue; }
    if ((m = t.match(/^(\d+)\. (.*)$/))) { flush(); blocks.push({ type: "num", n: m[1], text: m[2] }); continue; }
    para.push(t);
  }
  flush();
  return blocks;
}

// ---------------------------------------------------------------- inline text → runs

function decode(s) {
  return s.replace(/&lt;[^&]*?&gt;/g, BLANK) // a field not provided yet
    .replace(/&nbsp;/g, "\u00A0").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
}

const TOKEN = /(\*\*.+?\*\*|<b>.+?<\/b>|`[^`]+`|<br\/?>|\[PLACEHOLDER[^\]]*\]|\*[^*\s][^*]*?\*)/g;

function runs(text, style = {}) {
  const out = [];
  for (const part of text.split(TOKEN)) {
    if (!part) continue;
    if (/^<br\/?>$/.test(part)) out.push(new d.TextRun({ break: 1, ...style }));
    else if (part.startsWith("**")) out.push(...runs(part.slice(2, -2), { ...style, bold: true }));
    else if (part.startsWith("<b>")) out.push(...runs(part.slice(3, -4), { ...style, bold: true }));
    else if (part.startsWith("`")) out.push(new d.TextRun({ ...style, text: decode(part.slice(1, -1)), font: MONO, size: style.size ? style.size - 2 : 22 }));
    else if (part.startsWith("[PLACEHOLDER")) out.push(new d.TextRun({ ...style, text: decode(part), highlight: "yellow" }));
    else if (part.startsWith("*")) out.push(...runs(part.slice(1, -1), { ...style, italics: true }));
    else out.push(new d.TextRun({ ...style, text: decode(part) }));
  }
  return out;
}

const plain = (s) => decode(s.replace(/\*\*|<\/?b>|`/g, "").replace(/\*([^*]+)\*/g, "$1"));

// ---------------------------------------------------------------- document pieces

let breakNext = false; // next paragraph starts a new page
function P(opts) {
  if (breakNext) { opts.pageBreakBefore = true; breakNext = false; }
  return new d.Paragraph(opts);
}

const ALIGN = { center: d.AlignmentType.CENTER, right: d.AlignmentType.RIGHT };
const border = (sz = 4) => ({ style: d.BorderStyle.SINGLE, size: sz, color: "000000" });
const NOBORDER = { style: d.BorderStyle.NONE, size: 0, color: "FFFFFF" };

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function imagePara(file, max, after = 60, before = 120, capH) {
  const { w, h } = pngSize(file);
  const maxW = max || 554, maxH = capH || max || 860; // pixels at 96 dpi: text width by about 23 cm
  const k = Math.min(maxW / w, maxH / h);
  return P({
    alignment: d.AlignmentType.CENTER, keepNext: true, spacing: { before, after, line: 240 },
    children: [new d.ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width: Math.round(w * k), height: Math.round(h * k) } })],
  });
}

function box(label, w, h) {
  return new d.Table({
    alignment: d.AlignmentType.CENTER, width: { size: w, type: d.WidthType.DXA }, columnWidths: [w],
    rows: [new d.TableRow({
      height: { value: h, rule: d.HeightRule.EXACT },
      children: [new d.TableCell({
        width: { size: w, type: d.WidthType.DXA }, verticalAlign: d.VerticalAlign.CENTER,
        borders: { top: border(6), bottom: border(6), left: border(6), right: border(6) },
        children: [new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { line: 240 },
          children: [new d.TextRun({ text: label, color: "808080", size: 20, italics: true })] })],
      })],
    })],
  });
}

function columnWidths(rows) {
  const n = rows[0].length;
  if (n === 18) return [2340, ...Array(17).fill(Math.floor((CONTENT_W - 2340) / 17))]; // Gantt chart
  const minW = Array(n).fill(500), avg = Array(n).fill(0);
  for (const r of rows) r.forEach((c, j) => {
    const t = plain(cellText(c));
    const word = Math.max(0, ...t.split(/\s+/).map((x) => x.length));
    minW[j] = Math.max(minW[j], Math.min(word * 105 + 220, 2600));
    avg[j] += t.length / rows.length;
  });
  const base = minW.reduce((a, b) => a + b, 0);
  const k = base > CONTENT_W ? CONTENT_W / base : 1;
  const spare = Math.max(0, CONTENT_W - base * k);
  const wsum = avg.reduce((a, b) => a + b, 0) || 1;
  const w = minW.map((m, j) => Math.floor(m * k + (spare * avg[j]) / wsum));
  w[w.length - 1] += CONTENT_W - w.reduce((a, b) => a + b, 0);
  return w;
}

function cellText(c) {
  return c === "[PLACEHOLDER]" ? "" : c.replace(/\[PLACEHOLDER\]/g, "____");
}

function table(rows, opts = {}) {
  if (rows[0][0] === "Abbreviation" && rows.length > 30) { // two pairs per row to fit one page
    const items = rows.slice(1), half = Math.ceil(items.length / 2);
    rows = [[...rows[0], ...rows[0]], ...items.slice(0, half).map((r, i) => [...r, ...(items[half + i] || ["", ""])])];
  }
  const plainTable = rows[0].every((c) => c === ""); // layout table (cover, certificate)
  if (rows[0][0] === "Group Members" && rows[0].length === 2) return memberList(rows);
  if (rows[0][0] === "Group Members" && rows[0][2] === "Signature") return signedList(rows);
  const keep = rows.length <= 20; // keep small tables on one page
  const body = plainTable ? rows.slice(1) : rows;
  const widths = columnWidths(body);
  const gantt = rows[0].length === 18;
  const size = plainTable ? 24 : gantt ? 16 : 20;
  const b = plainTable ? NOBORDER : border();
  return new d.Table({
    width: { size: CONTENT_W, type: d.WidthType.DXA }, columnWidths: widths, alignment: d.AlignmentType.CENTER,
    rows: body.map((r, i) => new d.TableRow({
      tableHeader: !plainTable && i === 0, cantSplit: true,
      children: r.map((c, j) => new d.TableCell({
        width: { size: widths[j], type: d.WidthType.DXA },
        borders: { top: b, bottom: b, left: b, right: b },
        shading: !plainTable && i === 0 ? { type: d.ShadingType.CLEAR, color: "auto", fill: "D9D9D9" } : undefined,
        margins: { top: 40, bottom: 40, left: 80, right: 80 },
        verticalAlign: d.VerticalAlign.CENTER,
        children: [new d.Paragraph({
          keepNext: keep && i < body.length - 1,
          alignment: plainTable ? (opts.align === "center" ? d.AlignmentType.CENTER : d.AlignmentType.LEFT) : gantt && j > 0 ? d.AlignmentType.CENTER : d.AlignmentType.LEFT,
          spacing: { line: plainTable ? 276 : 240, before: plainTable && /^_{5,}$/.test(c) ? 840 : 0, after: 0 }, // room to sign above a signature line
          children: runs(cellText(c), { size, bold: (!plainTable && i === 0) || undefined }),
        })],
      })),
    })),
  });
}

function signedList(rows) { // acknowledgement: names, IDs and signature lines, no borders, room to sign
  const widths = [Math.round(CONTENT_W * 0.42), Math.round(CONTENT_W * 0.2)];
  widths.push(CONTENT_W - widths[0] - widths[1]);
  return new d.Table({
    width: { size: CONTENT_W, type: d.WidthType.DXA }, columnWidths: widths, alignment: d.AlignmentType.CENTER,
    borders: { top: NOBORDER, bottom: NOBORDER, left: NOBORDER, right: NOBORDER, insideHorizontal: NOBORDER, insideVertical: NOBORDER },
    rows: rows.map((r, i) => new d.TableRow({
      cantSplit: true,
      children: r.map((c, j) => new d.TableCell({
        width: { size: widths[j], type: d.WidthType.DXA }, verticalAlign: d.VerticalAlign.BOTTOM,
        borders: { top: NOBORDER, bottom: NOBORDER, left: NOBORDER, right: NOBORDER },
        margins: { top: 0, bottom: 0, left: 80, right: 80 },
        children: [new d.Paragraph({ keepNext: i < rows.length - 1, spacing: { line: 276, before: i === 0 ? 240 : 480, after: 0 },
          children: [new d.TextRun({ text: i > 0 && j === 2 ? "____________________" : plain(c), bold: i === 0 || undefined })] })],
      })),
    })),
  });
}

function memberList(rows) { // certificate: plain list, no borders
  const widths = [Math.round(CONTENT_W * 0.6), CONTENT_W - Math.round(CONTENT_W * 0.6)];
  return new d.Table({
    width: { size: CONTENT_W, type: d.WidthType.DXA }, columnWidths: widths, alignment: d.AlignmentType.CENTER,
    borders: { top: NOBORDER, bottom: NOBORDER, left: NOBORDER, right: NOBORDER, insideHorizontal: NOBORDER, insideVertical: NOBORDER },
    rows: rows.map((r, i) => new d.TableRow({
      children: r.map((c, j) => new d.TableCell({
        width: { size: widths[j], type: d.WidthType.DXA },
        borders: { top: NOBORDER, bottom: NOBORDER, left: NOBORDER, right: NOBORDER },
        margins: { top: 20, bottom: 20, left: j === 0 ? 720 : 80, right: 80 },
        children: [new d.Paragraph({ spacing: { line: 276, before: 0, after: 0 },
          children: [new d.TextRun({ text: plain(c), bold: true })] })],
      })),
    })),
  });
}

function hr() {
  return P({ border: { bottom: { style: d.BorderStyle.SINGLE, size: 12, color: "000000", space: 1 } }, spacing: { after: 240 }, children: [] });
}

function codeParas(lines, keepWithNext = false) {
  return lines.map((l, k) => P({
    spacing: { line: 240, before: k === 0 ? 120 : 0, after: k === lines.length - 1 ? 200 : 0 },
    indent: { left: 240, hanging: 240 }, keepNext: keepWithNext || undefined,
    shading: { type: d.ShadingType.CLEAR, color: "auto", fill: "F2F2F2" },
    keepLines: true,
    children: [new d.TextRun({ text: l.replace(/\t/g, "    ") || " ", font: MONO, size: 15 })],
  }));
}

// ---------------------------------------------------------------- collect contents and captions

const files = fs.readdirSync(REPORT).filter((f) => /^\d\d-.*\.md$/.test(f)).sort();
const parsed = Object.fromEntries(files.map((f) => [f, parse(fs.readFileSync(path.join(REPORT, f), "utf8"))]));

const SMALL = new Set(["of", "and", "the", "in", "for", "to", "a", "an", "on"]);
const titleCase = (s) => s.toLowerCase().split(" ").map((w, i) => (i && SMALL.has(w) ? w : w[0].toUpperCase() + w.slice(1))).join(" ");

const toc = [];      // { text, level, bm }
const captions = []; // { label, title, bm }
let bmCount = 0;
for (const f of files) {
  let chapter = null;
  for (const b of parsed[f]) {
    if (b.type === "chapterlabel") chapter = b.text;
    if (b.type === "h") {
      const front = f.startsWith("00") && b.level === 2 && !/CERTIFICATE|TABLE OF CONTENTS/.test(b.text);
      if (b.level === 1 && !f.startsWith("00")) {
        b.bm = `toc${++bmCount}`;
        const t = b.text.replace(/^APPENDIX ([A-C]): (.*)$/, (_, l, r) => `Appendix ${l}: ${titleCase(r)}`);
        toc.push({ text: chapter ? `${chapter}: ${titleCase(t)}` : t.startsWith("Appendix") ? t : titleCase(t), level: 1, bm: b.bm, bold: !!chapter });
      } else if (front) {
        b.bm = `toc${++bmCount}`;
        toc.push({ text: b.text, level: 1, bm: b.bm, front: true });
      } else if (b.level === 2 && chapter && /^\d+\.\d+ /.test(b.text)) {
        b.bm = `toc${++bmCount}`;
        toc.push({ text: b.text, level: 2, bm: b.bm });
      }
    }
    if (b.type === "caption") {
      const m = b.text.match(/^(Figure|Table) (\d+): (.*)$/);
      b.bm = `cap${++bmCount}`;
      captions.push({ label: `${m[1]} ${m[2]}`, title: m[3], bm: b.bm });
    }
  }
}

// ---------------------------------------------------------------- render blocks

function heading(b, file) {
  const centered = b.align === "center";
  const children = b.bm ? [new d.Bookmark({ id: b.bm, children: runs(b.text) })] : runs(b.text);
  if (file.startsWith("00") && b.level === 1) { // cover title
    return P({ alignment: d.AlignmentType.CENTER, spacing: { before: 0, after: 240, line: 300 }, children: runs(b.text, { bold: true, size: 32 }) });
  }
  if (b.level === 1 && !file.startsWith("00")) { // chapter, references or appendix title
    return P({
      heading: d.HeadingLevel.HEADING_1, alignment: d.AlignmentType.CENTER, keepNext: true,
      spacing: { before: 0, after: 360, line: 300 },
      border: { bottom: { style: d.BorderStyle.DOUBLE, size: 6, color: "000000", space: 4 } },
      children: [new d.Bookmark({ id: b.bm, children: runs(b.text, { bold: true, size: 32 }) })],
    });
  }
  if (centered) {
    return P({
      heading: b.bm ? d.HeadingLevel.HEADING_1 : undefined, alignment: d.AlignmentType.CENTER,
      spacing: { before: 0, after: 360 }, keepNext: true,
      children: b.bm ? [new d.Bookmark({ id: b.bm, children: runs(b.text, { bold: true, size: 32 }) })] : runs(b.text, { bold: true, size: 28 }),
    });
  }
  const level = b.level === 2 ? d.HeadingLevel.HEADING_2 : d.HeadingLevel.HEADING_3;
  return P({ heading: level, children });
}

function render(blocks, file) {
  const out = [];
  const tight = file === "00"; // cover and certificate use 1.15 spacing to fit one page
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i];
    switch (b.type) {
      case "pagebreak": breakNext = true; break;
      case "chapterlabel": break; // shown in the running header instead
      case "hr": if (file.startsWith("00")) out.push(hr()); break;
      case "h": out.push(heading(b, file)); break;
      case "caption": {
        const isTable = b.text.startsWith("Table");
        out.push(P({
          alignment: d.AlignmentType.CENTER, keepNext: isTable, spacing: { before: isTable ? 240 : 60, after: isTable ? 120 : 240, line: 276 },
          children: [new d.Bookmark({ id: b.bm, children: runs(b.text, { bold: true }) })],
        }));
        break;
      }
      case "image": // app screenshots (Figures 10-15) are kept short so the report stays under 50 pages
        out.push(imagePara(path.join(REPORT, b.src), b.max, b.after, undefined, /fig10\.png$/.test(b.src) ? 200 : /fig1[1-5]\.png$/.test(b.src) ? 300 : undefined)); break;
      case "box":
        out.push(P({ spacing: { before: 60, after: 0 }, keepNext: true, children: [] }));
        out.push(box(b.label, b.w, b.h));
        out.push(P({ spacing: { before: 0, after: 60 }, keepNext: true, children: [] }));
        break;
      case "code": {
        if (b.lang === "mermaid") {
          const cap = blocks.slice(i + 1).find((x) => x.type === "caption");
          const n = cap.text.match(/^Figure (\d+)/)[1];
          out.push(imagePara(path.join(REPORT, "figures", `fig${n}.png`)));
        } else if (b.lines[0] && b.lines[0].startsWith("Address for correspondence")) {
          b.lines.forEach((l, k) => out.push(P({
            spacing: { line: 300, before: k === 0 ? 240 : 0, after: 0 },
            children: runs(l.replace(/<[^>]+>/g, BLANK), { bold: k === 0 || undefined }),
          })));
        } else out.push(...codeParas(b.lines, blocks[i + 1] && blocks[i + 1].type === "caption"));
        break;
      }
      case "table": out.push(table(b.rows, { align: b.align })); out.push(P({ spacing: { after: 120 }, children: [] })); break;
      case "bullet":
        out.push(P({ numbering: { reference: "bullets", level: 0 }, alignment: d.AlignmentType.JUSTIFIED, spacing: { after: 60 }, children: runs(b.text) }));
        break;
      case "num":
        out.push(P({
          alignment: d.AlignmentType.JUSTIFIED, indent: { left: 480, hanging: 480 }, spacing: { after: 80 },
          tabStops: [{ type: d.TabStopType.LEFT, position: 480 }],
          children: [new d.TextRun(`${b.n}.\t`), ...runs(b.text)],
        }));
        break;
      case "para": {
        const al = b.align ? ALIGN[b.align] : d.AlignmentType.JUSTIFIED;
        // Devanagari in Nirmala UI has tall line metrics; fix its line pitch to that of 1.5-spaced Times New Roman.
        const hindi = /[\u0900-\u097F]/.test(b.text) ? { line: 420, lineRule: d.LineRuleType.EXACT, after: 120 } : undefined;
        out.push(P({ alignment: al, spacing: tight && b.align ? { line: 276, after: 120 } : hindi, children: runs(b.text) }));
        break;
      }
    }
  }
  return out;
}

// Generated contents and list of figures replace the hand-written tables in the front matter.
function contentsPage() {
  const tab = [{ type: d.TabStopType.RIGHT, position: CONTENT_W, leader: d.LeaderType.DOT }];
  const out = [P({ alignment: d.AlignmentType.CENTER, spacing: { after: 360 }, children: [new d.TextRun({ text: "TABLE OF CONTENTS", bold: true, size: 32 })] })];
  out.push(new d.Paragraph({ tabStops: [{ type: d.TabStopType.RIGHT, position: CONTENT_W }], spacing: { after: 120 }, children: [new d.TextRun({ text: "Contents", bold: true }), new d.TextRun({ text: "\tPage No.", bold: true })] }));
  for (const e of toc) {
    out.push(new d.Paragraph({
      tabStops: tab, indent: { left: e.level === 2 ? 480 : 0 },
      spacing: { line: 276, before: e.level === 1 && !e.front ? 120 : 0, after: 40 },
      children: [new d.TextRun({ text: e.text, bold: e.bold || undefined }), new d.TextRun("\t"), new d.PageReference(e.bm)],
    }));
  }
  return out;
}

function figuresTable() {
  const widths = [1300, CONTENT_W - 1300 - 1100, 1100];
  const cell = (children, w, bold, shade) => new d.TableCell({
    width: { size: w, type: d.WidthType.DXA }, margins: { top: 40, bottom: 40, left: 80, right: 80 },
    shading: shade ? { type: d.ShadingType.CLEAR, color: "auto", fill: "D9D9D9" } : undefined,
    borders: { top: border(), bottom: border(), left: border(), right: border() },
    children: [new d.Paragraph({ spacing: { line: 240 }, children: children.map((c) => (typeof c === "string" ? new d.TextRun({ text: c, bold, size: 22 }) : c)) })],
  });
  return new d.Table({
    width: { size: CONTENT_W, type: d.WidthType.DXA }, columnWidths: widths,
    rows: [
      new d.TableRow({ tableHeader: true, children: [cell(["No."], widths[0], true, true), cell(["Figure / Table Title"], widths[1], true, true), cell(["Page No."], widths[2], true, true)] }),
      ...[...captions.filter((c) => c.label.startsWith("Figure")), ...captions.filter((c) => c.label.startsWith("Table"))]
        .map((c) => new d.TableRow({ cantSplit: true, children: [cell([c.label], widths[0], true), cell([c.title], widths[1]), cell([new d.PageReference(c.bm)], widths[2])] })),
    ],
  });
}

function footer() {
  return new d.Footer({
    children: [new d.Paragraph({
      border: { top: { style: d.BorderStyle.SINGLE, size: 6, color: "000000", space: 4 } },
      tabStops: [{ type: d.TabStopType.RIGHT, position: CONTENT_W }],
      spacing: { line: 240 },
      children: [new d.TextRun({ text: "DEPARTMENT OF INFORMATION TECHNOLOGY, COLLEGE OF TECHNOLOGY, PANTNAGAR", size: 18 }), new d.TextRun({ children: ["\t", d.PageNumber.CURRENT], size: 20 })],
    })],
  });
}

function header(text) {
  return new d.Header({
    children: [new d.Paragraph({ alignment: d.AlignmentType.RIGHT, spacing: { line: 240, after: 0 }, children: [new d.TextRun({ text, bold: true, size: 22 })] })],
  });
}

// Cover page: its own airy layout (sections spread down the page, large logo) rather than
// the tight 1.15 spacing the certificate uses.
function coverPage(blocks) {
  const C = d.AlignmentType.CENTER;
  const line = (text, opts = {}) => P({
    alignment: C,
    spacing: { before: opts.before || 0, after: opts.after || 0, line: opts.line || 276 },
    children: runs(text, { size: opts.size || 24, bold: opts.bold }),
  });
  const out = [];
  for (const b of blocks) {
    if (b.type === "h") { out.push(line(b.text, { bold: true, size: 30, line: 300, after: 360 })); continue; }
    if (b.type === "image") {
      out.push(imagePara(path.join(REPORT, b.src), 190, 420, 420));
      continue;
    }
    if (b.type === "table") {
      const rows = b.rows.slice(1);
      const TW = CONTENT_W + 720; // a little wider than the text so the two name columns breathe
      const widths = [Math.round(TW * 0.53), TW - Math.round(TW * 0.53)];
      out.push(new d.Table({
        width: { size: TW, type: d.WidthType.DXA }, columnWidths: widths, alignment: C,
        borders: { top: NOBORDER, bottom: NOBORDER, left: NOBORDER, right: NOBORDER, insideHorizontal: NOBORDER, insideVertical: NOBORDER },
        rows: rows.map((r) => new d.TableRow({
          children: r.map((c, j) => new d.TableCell({
            width: { size: widths[j], type: d.WidthType.DXA },
            borders: { top: NOBORDER, bottom: NOBORDER, left: NOBORDER, right: NOBORDER },
            margins: { top: 0, bottom: 0, left: 0, right: 0 },
            children: [new d.Paragraph({ alignment: d.AlignmentType.LEFT,
              spacing: { line: 276, before: 0, after: 160 }, children: runs(c, { size: 24 }) })],
          })),
        })),
      }));
      continue;
    }
    if (b.type !== "para") continue;
    const parts = b.text.split(/<br\/?>/).map((s) => s.trim());
    const t = b.text;
    if (t.startsWith("**BACHELOR")) { // degree: one line each, spread out
      parts.forEach((s, k) => out.push(line(s.replace(/\*\*/g, ""), { bold: true, size: 26, before: k === 0 ? 360 : 0, after: k === parts.length - 1 ? 360 : 200 })));
    } else if (t.startsWith("**SUBMITTED")) {
      out.push(line(t, { size: 26, after: 280 }));
    } else if (t.startsWith("Under the able")) {
      out.push(line(parts[0], { size: 22, before: 360, after: 60 }));
      out.push(line(parts[1], { size: 26 }));
    } else if (t.startsWith("**DEPARTMENT")) { // department block and date
      parts.forEach((s, k) => out.push(line(s, { size: k === parts.length - 1 ? 24 : 26, line: 264, before: k === parts.length - 1 ? 60 : 0 })));
    } else if (t.startsWith("A Project Report")) {
      parts.forEach((s, k) => out.push(line(s, { size: k === 0 ? 24 : 23, line: 300 })));
    } else {
      out.push(line(t, { after: 360 }));
    }
  }
  return out;
}

// ---------------------------------------------------------------- assemble sections

const front = parsed[files[0]];
// Split the front matter at its page breaks: [cover, certificate, contents, ack, abstract, figures, abbreviations]
const pages = [[]];
for (const b of front) (b.type === "pagebreak" ? pages.push([]) : pages[pages.length - 1].push(b));

const sec1 = [];
breakNext = false; sec1.push(...coverPage(pages[0]));
breakNext = true; sec1.push(...render(pages[1], "00"));
breakNext = true; sec1.push(...contentsPage());

const sec2 = [];
breakNext = false; sec2.push(...render(pages[3], "00a"));
breakNext = true; sec2.push(...render(pages[4], "00a"));
breakNext = true; sec2.push(...render(pages[5].filter((b) => b.type === "h"), "00a"), figuresTable());
breakNext = true; sec2.push(...render(pages[6], "00a"));

const runningHead = (f) => {
  const label = parsed[f].find((b) => b.type === "chapterlabel");
  if (label) return label.text;
  const h = parsed[f].find((b) => b.type === "h" && b.level === 1).text;
  return h.startsWith("APPENDIX") ? h.replace(/^APPENDIX ([A-C]).*$/, "Appendix $1") : titleCase(h);
};
const body = files.slice(1).map((f) => { breakNext = false; return { head: runningHead(f), children: render(parsed[f], f) }; });

const pageProps = (numbers) => ({
  page: { size: { width: PAGE_W, height: PAGE_H }, margin: { ...MARGIN, footer: 708, header: 708 }, pageNumbers: numbers },
});

const doc = new d.Document({
  creator: "Department of Information Technology, COT, GBPUAT",
  title: "Automatic Number Plate Recognition System for Vehicle Identification using Optical Character Recognition",
  styles: {
    default: {
      document: { run: { font: FONT, size: 24 }, paragraph: { spacing: { line: 360, after: 120 } } },
      heading1: { run: { font: FONT, size: 32, bold: true, color: "000000" }, paragraph: { spacing: { before: 0, after: 360 }, keepNext: true } },
      heading2: { run: { font: FONT, size: 28, bold: true, color: "000000" }, paragraph: { spacing: { before: 360, after: 120 }, keepNext: true } },
      heading3: { run: { font: FONT, size: 24, bold: true, color: "000000" }, paragraph: { spacing: { before: 240, after: 80 }, keepNext: true } },
    },
  },
  numbering: {
    config: [{ reference: "bullets", levels: [{ level: 0, format: d.LevelFormat.BULLET, text: "\u2022", alignment: d.AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] }],
  },
  sections: [
    { properties: pageProps(undefined), children: sec1 },
    { properties: pageProps({ start: 1, formatType: d.NumberFormat.LOWER_ROMAN }), footers: { default: footer() }, children: sec2 },
    ...body.map((s, k) => ({
      properties: pageProps(k === 0 ? { start: 1, formatType: d.NumberFormat.DECIMAL } : { formatType: d.NumberFormat.DECIMAL }),
      headers: { default: header(s.head) }, footers: { default: footer() }, children: s.children,
    })),
  ],
});

d.Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf);
  console.log(`Wrote ${path.relative(process.cwd(), OUT)} (${toc.length} contents entries, ${captions.length} captions)`);
});
