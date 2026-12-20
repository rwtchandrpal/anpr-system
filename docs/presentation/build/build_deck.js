// Builds docs/presentation/Project_Presentation.pptx (40 slides, four sections) and
// docs/presentation/Presentation_Notes.md (slide titles, speaker notes, references).
//
// Facts come from the project report and repository; measured numbers are labelled as such,
// and planned work (fine-tuning, accuracy evaluation, pilot) is labelled as planned.
// Pipeline pictures in ../assets come from make_visuals.py (real models on a synthetic image).
//
// Run:  node build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

// pptxgenjs cannot write theme colours, so the deck's colour scheme and fonts are set here after
// writing: scheme colours used on the slides then resolve to THEME.
async function applyTheme(file, theme) {
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const part = "ppt/theme/theme1.xml";
  let xml = await zip.file(part).async("string");
  const clr = (k) => (k === "dk1" || k === "lt1") ? `<a:${k}><a:srgbClr val="${theme.colors[k]}"/></a:${k}>` : `<a:${k}><a:srgbClr val="${theme.colors[k]}"/></a:${k}>`;
  const keys = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];
  xml = xml.replace(/<a:clrScheme[^>]*>[\s\S]*?<\/a:clrScheme>/, `<a:clrScheme name="${theme.name}">${keys.map(clr).join("")}</a:clrScheme>`);
  xml = xml.replace(/(<a:majorFont>\s*<a:latin typeface=")[^"]*/, `$1${theme.headFontFace}`);
  xml = xml.replace(/(<a:minorFont>\s*<a:latin typeface=")[^"]*/, `$1${theme.bodyFontFace}`);
  zip.file(part, xml);
  for (const name of Object.keys(zip.files)) {
    if (zip.files[name].dir) { delete zip.files[name]; continue; }
    if (!name.endsWith(".xml")) continue;
    const x = await zip.file(name).async("string");
    const bad = x.match(/<a:srgbClr val="((?![0-9A-Fa-f]{6}")[^"]*)"/);
    if (bad) throw new Error(`${name}: colour ${bad[1]} is not six hex digits`);
    if (x.includes('<c:crossesAt val="autoZero"/>')) zip.file(name, x.replaceAll('<c:crossesAt val="autoZero"/>', '<c:crosses val="autoZero"/>'));
  }
  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "Project_Presentation.pptx");
const NOTES_MD = path.join(ROOT, "Presentation_Notes.md");
const FIG = path.join(ROOT, "assets"); // trimmed copies of ../report/figures, made by make_visuals.py
const ASSET = path.join(ROOT, "assets");

const THEME = {
  name: "Gate ANPR",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "16243A", lt1: "FFFFFF", dk2: "46546A", lt2: "EEF2F7",
    accent1: "16243A", accent2: "1E8E5A", accent3: "D98E04", accent4: "B83227",
    accent5: "1F6FB2", accent6: "6B7280", hlink: "1F6FB2", folHlink: "5B4B8A",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Automatic Number Plate Recognition System for Vehicle Identification using OCR";
pres.author = "Department of Information Technology, COT, GBPUAT";
const C = pres.SchemeColor;
const NAVY = C.accent1, GREEN = C.accent2, AMBER = C.accent3, RED = C.accent4, BLUE = C.accent5, GREY = C.accent6;
const TINT = C.background2, WHITE = C.background1, TEXT = C.text1, MUTED = C.text2;

const W = 13.333, M = 0.6, CW = W - 2 * M;
const TOP = 1.35; // content top

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: NAVY },
  objects: [],
  slideNumber: { x: 12.35, y: 6.95, w: 0.6, h: 0.35, fontSize: 12, color: "CBD5E1", align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.32, w: CW, h: 0.85, fontSize: 32, bold: true,
      color: NAVY, fontFace: THEME.headFontFace, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.35, y: 6.95, w: 0.6, h: 0.35, fontSize: 12, color: GREY, align: "right" },
});

// ---------------------------------------------------------------- helpers
const notesLog = []; // { n, title, notes, section }
let section = "";
let count = 0;

function addSection(title) { section = title; pres.addSection({ title }); }

function content(title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addNotes(notes);
  notesLog.push({ n: ++count, title, notes, section });
  return s;
}

function dark(title, notes) {
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: section });
  s.addNotes(notes);
  notesLog.push({ n: ++count, title, notes, section });
  return s;
}

function text(s, t, o) { s.addText(t, { isTextBox: true, margin: 0, fontSize: 16, color: TEXT, valign: "top", ...o }); }

function bullets(s, items, o) {
  const arr = items.map((it, i) => {
    const runs = typeof it === "string" ? [{ text: it }] : it;
    return runs.map((r, k) => ({
      text: r.text,
      options: { bold: r.bold, color: r.color, italic: r.italic,
        ...(k === 0 ? { bullet: { indent: 18 }, paraSpaceAfter: 6 } : {}),
        ...(k === runs.length - 1 && i < items.length - 1 ? { breakLine: true } : {}) },
    }));
  }).flat();
  s.addText(arr, { isTextBox: true, margin: 0, color: TEXT, valign: "top", ...o, fontSize: (o.fontSize || 16) + 2 });
}

function card(s, x, y, w, h, head, body, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: o.fill || TINT },
    line: { color: o.line || o.fill || TINT, width: 1 }, objectName: `card ${head}` });
  const pad = 0.18;
  let ty = y + pad;
  if (o.num !== undefined) {
    s.addShape(pres.shapes.OVAL, { x: x + pad, y: y + pad, w: 0.46, h: 0.46, fill: { color: o.numColor || NAVY }, line: { color: o.numColor || NAVY } });
    text(s, String(o.num), { x: x + pad, y: y + pad, w: 0.46, h: 0.46, fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle" });
  }
  const hx = o.num !== undefined ? x + pad + 0.58 : x + pad;
  text(s, head, { x: hx, y: ty, w: w - (hx - x) - pad, h: o.num !== undefined ? 0.46 : 0.4, fontSize: (o.headSize || 17) + 2, bold: true,
    color: o.headColor || NAVY, valign: "middle", fontFace: THEME.headFontFace });
  ty += o.num !== undefined ? 0.56 : 0.48;
  if (body) {
    if (Array.isArray(body)) bullets(s, body, { x: x + pad, y: ty, w: w - 2 * pad, h: y + h - ty - pad, fontSize: (o.size || 14) + 1 });
    else text(s, body, { x: x + pad, y: ty + 0.05, w: w - 2 * pad, h: y + h - ty - pad, fontSize: (o.size || 14) + 3, color: o.bodyColor || TEXT });
  }
}

function pill(s, x, y, w, label, color) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.34, rectRadius: 0.17, fill: { color }, line: { color } });
  text(s, label, { x, y, w, h: 0.34, fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle" });
}

function source(s, t) {
  text(s, t, { x: M, y: 6.93, w: 11.4, h: 0.38, fontSize: 11, color: GREY, italic: true, valign: "middle" });
}

function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }

function image(s, file, x, y, w, h, o = {}) {
  const { w: pw, h: ph } = pngSize(file);
  const k = Math.min(w / pw, h / ph);
  const iw = pw * k, ih = ph * k;
  const ix = o.align === "left" ? x : x + (w - iw) / 2, iy = o.valign === "top" ? y : y + (h - ih) / 2;
  s.addImage({ path: file, x: ix, y: iy, w: iw, h: ih, altText: o.alt || path.basename(file) });
  if (o.border) s.addShape(pres.shapes.RECTANGLE, { x: ix, y: iy, w: iw, h: ih, fill: { type: "none" }, line: { color: "CBD5E1", width: 1 } });
  return { x: ix, y: iy, w: iw, h: ih };
}

function arrow(s, x1, y1, x2, y2, color = MUTED) {
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1, line: { color, width: 2, endArrowType: "triangle" } });
}

function box(s, x, y, w, h, label, o = {}) {
  s.addShape(o.shape || pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06, fill: { color: o.fill || TINT },
    line: { color: o.line || NAVY, width: 1.5 } });
  text(s, label, { x: x + 0.05, y, w: w - 0.1, h, fontSize: o.size || 14, bold: o.bold, color: o.color || TEXT, align: "center", valign: "middle" });
}

function table(s, rows, o) {
  const head = rows[0].map((t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: (o.headSize || 14) + 2 } }));
  const body = rows.slice(1).map((r, i) => r.map((t) => (typeof t === "object" ? t : { text: t, options: { fill: { color: i % 2 ? TINT : WHITE } } })));
  s.addTable([head, ...body], { x: o.x, y: o.y, w: o.w, colW: o.colW, fontSize: (o.size || 13) + 3, color: TEXT, valign: "middle",
    border: { type: "solid", pt: 0.75, color: "CBD5E1" }, margin: 0.06, rowH: o.rowH, autoPage: false });
}

// ---------------------------------------------------------------- references (numbered as cited in the deck)
const REFS = [
  "Laroca, R. et al. (2018). A Robust Real-Time Automatic License Plate Recognition Based on the YOLO Detector. IJCNN. https://doi.org/10.1109/IJCNN.2018.8489629",
  "Laroca, R. et al. (2021). An Efficient and Layout-Independent Automatic License Plate Recognition System Based on the YOLO Detector. IET Intelligent Transport Systems. https://doi.org/10.1049/itr2.12030",
  "Usama, M., Anwar, H., Anwar, A. and Anwar, S. (2022). Vehicle and License Plate Recognition with Novel Dataset for Toll Collection. arXiv:2202.05631. https://arxiv.org/abs/2202.05631",
  "Shashirangana, J., Padmasiri, H., Meedeniya, D. and Perera, C. (2021). Automated License Plate Recognition: A Survey on Methods and Techniques. IEEE Access, 9. https://doi.org/10.1109/ACCESS.2020.3047929",
  "Shi, B., Bai, X. and Yao, C. (2017). An End-to-End Trainable Neural Network for Image-Based Sequence Recognition. IEEE TPAMI. https://doi.org/10.1109/TPAMI.2016.2646371",
  "Zherzdev, S. and Gruzdev, A. (2018). LPRNet: License Plate Recognition via Deep Neural Networks. arXiv:1806.10447. https://arxiv.org/abs/1806.10447",
  "Hassani, A. et al. (2021). Escaping the Big Data Paradigm with Compact Transformers. arXiv:2104.05704. https://arxiv.org/abs/2104.05704",
  "Wang, C.-Y., Yeh, I.-H. and Liao, H.-Y. M. (2024). YOLOv9: Learning What You Want to Learn Using Programmable Gradient Information. arXiv:2402.13616. https://arxiv.org/abs/2402.13616",
  "Zhang, Y. et al. (2022). ByteTrack: Multi-Object Tracking by Associating Every Detection Box. ECCV. https://arxiv.org/abs/2110.06864",
  "Tanwar, S., Tiwari, A. and Chowdhry, R. (2021). Indian Licence Plate Dataset in the Wild. arXiv:2111.06054. https://arxiv.org/abs/2111.06054",
  "Laroca, R. et al. (2022). On the Cross-dataset Generalization in License Plate Recognition. VISAPP. https://arxiv.org/abs/2201.00267",
  "Laroca, R. et al. (2023). Do We Train on Test Data? The Impact of Near-Duplicates on License Plate Recognition. IJCNN. https://arxiv.org/abs/2304.04653",
  "Shabaninia, E., Asadi-zeydabadi, F. and Nezamabadi-pour, H. (2025). Layout-Independent License Plate Recognition via Integrated Vision and Language Models. arXiv:2510.10533. https://arxiv.org/abs/2510.10533",
  "Ministry of Road Transport and Highways (2021). Notification G.S.R. 594(E): Bharat series registration mark. https://pib.gov.in/PressReleasePage.aspx?PRID=1749764",
  "Ministry of Road Transport and Highways. Central Motor Vehicles Rules, 1989, Rules 50 and 51. https://cgtransport.gov.in/Notification/CMVR_1989.pdf",
  "Government of India (2023). The Digital Personal Data Protection Act, 2023 (No. 22 of 2023).",
  "ankandrew. open-image-models: pretrained plate detection models (MIT licence). https://github.com/ankandrew/open-image-models",
  "ankandrew. fast-plate-ocr: lightweight licence plate OCR (MIT licence). https://github.com/ankandrew/fast-plate-ocr",
  "IURS. NPDS: Number Plate Detection Dataset, v1. Mendeley Data, CC BY 4.0. https://doi.org/10.17632/sxrnr7hwtk.1",
];

// ================================================================ SECTION 1
addSection("Introduction, problem and research");

// 1 Title
{
  const s = dark("Title", "Good morning respected HOD, our guide and faculty members. We are presenting our B.Tech final-year project, course TIT-495 A: an Automatic Number Plate Recognition system for vehicle identification using OCR, which we call the Gate Vehicle Entry System. Introduce the four team members by name and ID, and thank our guide. Say that the talk has four parts and each of us presents one, and that a live demonstration of the working model follows the presentation.");
  s.addImage({ path: path.join(FIG, "logo.png"), x: (W - 1.25) / 2, y: 0.35, w: 1.25, h: 1.25, altText: "GBPUAT logo" });
  text(s, "Automatic Number Plate Recognition System for Vehicle Identification using Optical Character Recognition",
    { x: 0.8, y: 1.7, w: W - 1.6, h: 1.25, fontSize: 28, bold: true, color: WHITE, align: "center", valign: "middle", fontFace: THEME.headFontFace });
  text(s, "Gate Vehicle Entry System  ·  B.Tech (IT) Project, TIT-495 A", { x: 1, y: 3.0, w: W - 2, h: 0.45, fontSize: 18, color: "CBD5E1", align: "center" });
  const team = [["Chandr Pal Singh Rawat", "60648"], ["Harshvardhan Kant", "60620"], ["Deepanshu Devtalla", "60920"], ["Komal", "62610"]];
  team.forEach(([n, id], i) => {
    const x = 1.6 + (i % 2) * 5.2, y = 3.75 + Math.floor(i / 2) * 0.62;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.9, h: 0.5, rectRadius: 0.08, fill: { color: "24375A" }, line: { color: "24375A" } });
    text(s, [{ text: n, options: { bold: true } }, { text: `   ID ${id}`, options: { color: "CBD5E1" } }], { x: x + 0.2, y, w: 4.5, h: 0.5, fontSize: 16, color: WHITE, valign: "middle" });
  });
  text(s, [{ text: "Under the guidance of " }, { text: "Er. Subodh Prasad", options: { bold: true } }, { text: ", Assistant Professor" }],
    { x: 1, y: 5.15, w: W - 2, h: 0.4, fontSize: 16, color: WHITE, align: "center" });
  text(s, "Department of Information Technology, College of Technology\nGovind Ballabh Pant University of Agriculture and Technology, Pantnagar  ·  December 2026",
    { x: 1, y: 5.75, w: W - 2, h: 0.8, fontSize: 14, color: "CBD5E1", align: "center" });
}

// 2 Outline
{
  const s = content("Presentation Outline", "This slide gives the route of the talk. We start with the problem at our own campus gate and what research says about solving it, then explain our approach and the technical concepts behind it, then the architecture and how we are building it, and finally testing, the plan and the expected outcomes. Mention that a live demonstration follows the slides.");
  const topics = ["Background and overview", "Problem and motivation", "Objectives and scope", "Existing systems and research", "Proposed solution",
    "Technical concepts", "Technology stack", "Architecture and design", "Implementation methodology", "Testing and evaluation",
    "Project planning", "Outcomes and future scope"];
  topics.forEach((t, i) => {
    const col = Math.floor(i / 4), row = i % 4;
    const x = M + col * 4.1, y = TOP + 0.15 + row * 1.3;
    card(s, x, y, 3.85, 1.05, t, null, { num: i + 1, headSize: 17 });
  });
}

// 3 Background
{
  const s = content("Background: Vehicle Entry at the Campus Gate", "At the main gate a guard must decide in a few seconds whether a vehicle belongs to the campus or is a visitor, and must also keep a record of visitors. Today this is done by eye and by hand. ANPR, automatic number plate recognition, is a computer-vision technique that finds the plate in an image and reads it with OCR. Our project applies it to this gate: the system reads the plate, checks it against the vehicles registered by the college, and advises the guard. Stress the key idea: the system advises, the guard decides.");
  bullets(s, [
    "The guard must decide within seconds: campus vehicle or visitor?",
    "Visitors must be recorded for later reference",
    "Today both are done by eye and by hand",
    [{ text: "ANPR", bold: true }, { text: " locates a vehicle's number plate in an image and reads it with " }, { text: "OCR", bold: true }],
    [{ text: "Our system reads the plate, checks the registered list and " }, { text: "advises", bold: true }, { text: " the guard: Allow or Check" }],
  ], { x: M, y: TOP + 0.2, w: 6.0, h: 4.8, fontSize: 18 });
  const steps = [["Vehicle arrives", TINT], ["Plate read", TINT], ["Registered list checked", TINT], ["Guard advised", TINT]];
  steps.forEach(([t], i) => {
    const y = TOP + 0.2 + i * 1.25;
    box(s, 7.6, y, 4.6, 0.85, t, { size: 17, bold: true });
    if (i < steps.length - 1) arrow(s, 9.9, y + 0.85, 9.9, y + 1.25);
  });
}

// 4 Existing process
{
  const s = content("Existing Gate Process", "Describe how the gate works today. The guard looks for a tag on the windscreen. Tagged cars pass and are not written down anywhere. Bikes pass and are not recorded. Untagged cars are stopped and the guard writes the number, time and destination in a paper register. The whole decision rests on the tag, not on the vehicle itself.");
  box(s, M, 3.35, 2.2, 0.9, "Vehicle arrives", { size: 16, bold: true, line: RED });
  s.addShape(pres.shapes.DIAMOND, { x: 3.35, y: 2.75, w: 2.6, h: 2.1, fill: { color: "FEF9E7" }, line: { color: AMBER, width: 1.5 } });
  text(s, "Tag on\nwindscreen?", { x: 3.35, y: 2.75, w: 2.6, h: 2.1, fontSize: 16, bold: true, align: "center", valign: "middle" });
  arrow(s, M + 2.2, 3.8, 3.35, 3.8);
  const outs = [["Tagged car", "passes, no record", 1.45], ["Bike", "passes, no record", 3.25], ["Untagged car", "stopped by guard", 5.05]];
  outs.forEach(([h, b, y]) => {
    s.addShape(pres.shapes.LINE, { x: 5.95, y: 3.8, w: 0.6, h: 0, line: { color: MUTED, width: 2 } });
    arrow(s, 6.55, Math.min(3.8, y + 0.45), 6.55, Math.max(3.8, y + 0.45));
    arrow(s, 6.55, y + 0.45, 7.1, y + 0.45);
    card(s, 7.1, y, 2.7, 1.1, h, b, { fill: "FDECEA", headColor: RED, headSize: 15, size: 13 });
  });
  arrow(s, 9.8, 5.6, 10.2, 5.6);
  card(s, 10.2, 4.75, 2.55, 1.75, "Paper register", "number, time, destination written by hand", { fill: "FDECEA", headColor: RED, headSize: 15, size: 13 });
  text(s, "The decision depends on a tag, not on the vehicle itself.", { x: M, y: TOP + 0.05, w: CW, h: 0.5, fontSize: 18, italic: true, color: MUTED });
}

// 5 Challenges
{
  const s = content("Challenges in the Current System", "Walk through the six problems. The most serious is the first: a tag only proves that a tag exists, so a moved or copied tag lets an unregistered vehicle in. Handwriting is slow and error-prone. Paper cannot be searched. Tagged vehicles leave no record at all. There are no summaries such as busy hours. And ready-made plate readers are built for other countries and usually send data to the cloud.");
  const items = [
    ["Tag, not vehicle", "A moved or copied tag lets an unregistered vehicle pass unnoticed"],
    ["Handwritten entries", "Vehicles wait at the gate; writing mistakes creep in"],
    ["Paper cannot be searched", "Finding one vehicle means turning pages; the register can be lost"],
    ["No record of tagged vehicles", "No evidence of when a registered vehicle entered"],
    ["No summary information", "Busy hours, visitor counts and visit purposes are unknown"],
    ["Off-the-shelf readers do not fit", "Tuned for foreign plates, costly, often cloud-based"],
  ];
  items.forEach(([h, b], i) => {
    const x = M + (i % 3) * 4.1, y = TOP + 0.2 + Math.floor(i / 3) * 2.6;
    card(s, x, y, 3.85, 2.3, h, b, { num: i + 1, numColor: RED, size: 15, headSize: 16 });
  });
}

// 6 Problem statement and motivation
{
  const s = content("Problem Statement and Motivation", "Read the problem statement clearly. Then give three motivations. Safety: a wrong Allow admits an unregistered vehicle, so the design must make that error as rare as possible. Indian plates: research shows that models trained on foreign data do not perform well on Indian plates, so the problem is not solved by buying a product. Privacy: plate, time and image together are personal data under the DPDP Act 2023, so we keep everything on the campus network.");
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: TOP + 0.1, w: CW, h: 1.75, rectRadius: 0.08, fill: { color: NAVY }, line: { color: NAVY } });
  text(s, [{ text: "Problem statement:  ", options: { bold: true, color: "F6C453" } },
    { text: "Design and build an offline system that reads Indian number plates at the campus gate, checks them against the college's registered vehicles, advises the guard to Allow or Check, and keeps a searchable, audited record of every entry, without ever giving Allow on a doubtful read." }],
  { x: M + 0.35, y: TOP + 0.1, w: CW - 0.7, h: 1.75, fontSize: 18, color: WHITE, valign: "middle" });
  const mot = [
    ["Safety first", "A wrong Allow admits an unregistered vehicle: the worst possible error. Every doubtful case must go to the guard.", AMBER],
    ["Indian plates are hard", "Models trained on foreign data \"do not perform well\" on Indian plates [10]; two-row and BH-series plates add variety [14].", BLUE],
    ["Privacy and cost", "Plate, time and image are personal data under the DPDP Act 2023 [16]; the system must run offline on low-cost hardware.", GREEN],
  ];
  mot.forEach(([h, b, c], i) => card(s, M + i * 4.1, TOP + 2.25, 3.85, 2.95, h, b, { num: i + 1, numColor: c, size: 15 }));
  source(s, "Sources: [10] Tanwar et al., 2021; [14] MoRTH BH-series notification, 2021; [16] DPDP Act, 2023.");
}

// 7 Objectives
{
  const s = content("Objectives of the Project", "Present the seven objectives. One to four concern recognition, the safe decision, the guard screen and the record. Five and six concern administration and data protection. Seven is about measuring accuracy fairly, which is an important research objective: we compare pretrained and fine-tuned models on a locked test set that shares no plate with the training data.");
  const obj = [
    "Read Indian plates (standard and BH) from a photo, video or live camera on a CPU laptop",
    "Give Allow only for an exact, confident, valid match with an active registered vehicle; Check otherwise",
    "Show the result to the guard within about 2 s; visitor entry or correction in at most 3 clicks",
    "Record each passage as one entry with raw OCR output, corrections and model version",
    "Admin dashboard: vehicles, CSV/Excel import, fuzzy search, reports, users and settings",
    "Protect personal data: role checks, audit log, image retention limit, HTTPS, offline",
    "Measure accuracy fairly with plate-disjoint splits and a locked test set; compare pretrained vs fine-tuned",
  ];
  obj.forEach((t, i) => {
    const col = i < 4 ? 0 : 1, row = i < 4 ? i : i - 4;
    const x = M + col * 6.15, y = TOP + 0.15 + row * 1.32;
    s.addShape(pres.shapes.OVAL, { x, y: y + 0.1, w: 0.55, h: 0.55, fill: { color: NAVY }, line: { color: NAVY } });
    text(s, `O${i + 1}`, { x, y: y + 0.1, w: 0.55, h: 0.55, fontSize: 14, bold: true, color: WHITE, align: "center", valign: "middle" });
    text(s, t, { x: x + 0.75, y, w: 5.2, h: 1.15, fontSize: 18, valign: "middle" });
  });
}

// 8 Scope
{
  const s = content("Scope, Use Cases and Limitations", "Explain what is in scope for this version: one camera at the main entry, cars and large vehicles, daylight, entering vehicles only. The main users are the guard and the admin, plus the camera worker as a system actor. Be honest about limits: no barrier control, bikes and night-time are out of scope for this version, and accuracy depends on fine-tuning with Indian gate images.");
  card(s, M, TOP + 0.15, 3.85, 5.1, "In scope", ["One camera at the main entry gate", "Cars and large vehicles, entering", "Daylight operation", "Standard state/RTO and BH-series plates", "Photo, recorded video and live camera"], { fill: "E8F5EE", headColor: GREEN, size: 15 });
  card(s, M + 4.1, TOP + 0.15, 3.85, 5.1, "Use cases", ["Guard: live Allow/Check, visitor purpose, plate correction, manual entry", "Admin: vehicles, import, search, reports, users, settings, audit", "Worker: post one read per vehicle, heartbeat"], { size: 15 });
  card(s, M + 8.2, TOP + 0.15, 3.85, 5.1, "Out of scope and limits", ["No barrier control: the guard decides", "Bikes, exit gate and night-time not covered", "Camera within about 30° of straight-on", "Accuracy depends on fine-tuning with Indian gate images"], { fill: "FDECEA", headColor: RED, size: 15 });
}

// 9 Existing approaches
{
  const s = content("Existing Approaches to Vehicle Identification", "Compare the four approaches. The manual tag system is what we have now. Classical image processing finds plates with edges and morphology; surveys note many such methods work mostly in daylight and break with clutter. Deep-learning pipelines use a one-stage detector plus OCR and are the current state of the art. Commercial products are accurate on their own country's plates but are costly, closed and often cloud-based. Our project builds a deep-learning pipeline that runs offline.");
  table(s, [
    ["Approach", "How it works", "Strengths", "Weaknesses"],
    ["Manual tag and register", "Guard checks a windscreen tag; writes visitors in a book", "No equipment", "Tag can be moved; no search; no records of tagged vehicles"],
    ["Classical image processing", "Edges, morphology, connected components, template OCR", "Simple, fast", "Breaks with clutter and varied plates; many work mostly in daylight [4]"],
    ["Deep-learning ANPR", "One-stage detector (YOLO) + segmentation-free OCR", "Accurate in real scenes; runs in real time [1], [2]", "Needs training data from the target country"],
    ["Commercial ANPR products", "Vendor hardware or cloud service", "Ready to use", "Costly; tuned for other countries; data leaves campus"],
  ], { x: M, y: TOP + 0.2, w: CW, colW: [2.6, 3.4, 2.7, 3.43], size: 14 });
  source(s, "Sources: [1] Laroca et al., 2018; [2] Laroca et al., 2021; [4] Shashirangana et al., 2021.");
}

// 10 Literature review
{
  const s = content("Literature Review: Key Findings", "Summarise six findings and what each means for us. YOLO-based pipelines reach high accuracy in real time. Segmentation-free OCR such as CRNN reads the whole plate at once. Models trained abroad do not transfer well to Indian plates. Near-duplicate images shared between training and test sets inflate published accuracies, which is why we split by plate. Explain that these are results reported by the papers, not our results.");
  table(s, [
    ["Study", "Reported finding", "What we take from it"],
    ["Laroca et al., 2018 [1]", "YOLO-based ALPR: 93.53% recognition at 47 fps (SSIG); commercial systems below 70% on UFPR-ALPR", "One-stage detectors suit real-time gates"],
    ["Laroca et al., 2021 [2]", "Layout-independent YOLO system: 96.9% average across eight datasets", "Handle one-row and two-row layouts"],
    ["Usama et al., 2022 [3]", "YOLO variants: plate detection mAP@0.5 of 98.5% on South Asian traffic", "Small YOLO detectors are enough"],
    ["Shi et al., 2017 [5]", "CRNN + CTC reads whole text lines without segmenting characters", "Use segmentation-free OCR"],
    ["Tanwar et al., 2021 [10]", "Models trained on foreign data \"do not perform well\" on Indian plates", "Fine-tune on Indian images"],
    ["Laroca et al., 2023 [12]", "Near-duplicates in train and test sets inflate results and change model rankings", "Split by plate; lock the test set"],
  ], { x: M, y: TOP + 0.1, w: CW, colW: [2.7, 6.0, 3.43], size: 13 });
  source(s, "Figures quoted are results reported in the cited papers, not results of this project.");
}

// ================================================================ SECTION 2
addSection("Proposed solution and technical concepts");

// 11 Research gaps
{
  const s = content("Research Gaps and How We Address Them", "Connect the literature to our design. Gap one: published systems target other countries. Gap two: reported accuracies often suffer from data leakage. Gap three: most work stops at reading the plate, but a gate needs a decision, a record and reports. Gap four: few systems define what happens when the read is doubtful. For each gap, say our response.");
  const gaps = [
    ["Few systems for Indian plates and BH series", "Indian plate grammar + fine-tuning on our own gate images"],
    ["Accuracy inflated by data leakage", "Plate-disjoint splits and a locked test set never used for training"],
    ["Research stops at reading the plate", "Complete gate workflow: decision, visitor entry, records, reports"],
    ["Unclear behaviour on doubtful reads", "Confidence gating: any doubt or error gives Check, never Allow"],
  ];
  text(s, "Gap in existing work", { x: M, y: TOP + 0.05, w: 5.2, h: 0.4, fontSize: 16, bold: true, color: RED });
  text(s, "Our response", { x: 7.3, y: TOP + 0.05, w: 5.4, h: 0.4, fontSize: 16, bold: true, color: GREEN });
  gaps.forEach(([g, r], i) => {
    const y = TOP + 0.55 + i * 1.25;
    box(s, M, y, 5.4, 1.0, g, { fill: "FDECEA", line: RED, size: 18 });
    arrow(s, M + 5.5, y + 0.5, 7.2, y + 0.5, NAVY);
    box(s, 7.3, y, 5.43, 1.0, r, { fill: "E8F5EE", line: GREEN, size: 18 });
  });
}

// 12 Approach
{
  const s = content("Our Approach: The System Advises, the Guard Decides", "This is the core idea of the project. The system gives only two results. Allow is given only when all conditions hold: the plate is read, the format is valid, the confidence is at or above the threshold of 0.80, and the plate matches exactly an active, unexpired registered vehicle. Everything else is Check, including any internal error. A near match can be suggested, but never produces Allow. The guard always makes the final decision.");
  card(s, M, TOP + 0.15, 5.9, 3.6, "ALLOW  (green, tick icon)", ["Plate read and format valid", "Confidence at or above threshold (default 0.80)", "Exact match with a registered vehicle", "Vehicle active and not expired"], { fill: "E8F5EE", headColor: GREEN, size: 16, headSize: 20 });
  card(s, M + 6.2, TOP + 0.15, 5.93, 3.6, "CHECK  (amber, warning icon)", ["Visitor, unreadable or invalid plate", "Low confidence", "Blocked, inactive or expired registration", "Any internal error (fail to Check)"], { fill: "FEF5E0", headColor: AMBER, size: 16, headSize: 20 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: TOP + 4.0, w: CW, h: 1.2, rectRadius: 0.08, fill: { color: NAVY }, line: { color: NAVY } });
  text(s, "A wrong Allow is the worst error, so every doubtful case goes to the guard. Near matches may be suggested (\"Did you mean …?\") but never give Allow.",
    { x: M + 0.3, y: TOP + 4.0, w: CW - 0.6, h: 1.2, fontSize: 18, color: WHITE, valign: "middle" });
}

// 13 Proposed workflow
{
  const s = content("Proposed System Workflow", "Compare the two workflows in the figure. In the existing workflow the decision depends on the tag and only untagged cars are recorded on paper. In the proposed system the camera reads the plate, the system checks it, and the screen shows Allow or Check. On Check the guard adds the purpose of the visit or corrects the plate. Every vehicle let in leaves a saved, searchable entry.");
  image(s, path.join(FIG, "fig1.png"), M, TOP, 6.6, 5.45, { align: "left", alt: "Existing manual workflow compared with the proposed system" });
  bullets(s, [
    [{ text: "Plate-based: ", bold: true }, { text: "a moved or copied tag no longer works" }],
    [{ text: "Every entry saved: ", bold: true }, { text: "registered vehicles and visitors" }],
    [{ text: "Less work for the guard: ", bold: true }, { text: "only the visit purpose or a correction" }],
    [{ text: "Guard stays in charge: ", bold: true }, { text: "the system never opens a barrier" }],
  ], { x: 7.6, y: TOP + 0.6, w: 5.1, h: 4.6, fontSize: 18 });
}

// 14 Key features
{
  const s = content("Key Features", "Present six features. Point out that each one maps to a problem from the earlier slide: plate-based decisions fix the tag problem, fast visitor entry fixes handwriting, one entry per vehicle and the searchable record fix the paper register, reports give summaries, and offline operation addresses privacy and cost.");
  const f = [
    ["Plate-based decision", "Exact comparison with the registered list"],
    ["Fast visitor entry", "Plate and time pre-filled; purpose in at most 3 clicks"],
    ["Misread handling", "Guard correction re-runs the same rule; \"Did you mean …?\""],
    ["One entry per vehicle", "Tracking, voting and a duplicate window on live video"],
    ["Search and reports", "Exact, partial and fuzzy search; daily, hourly and purpose reports"],
    ["Private and offline", "Role checks, audit log, image retention, no external services"],
  ];
  f.forEach(([h, b], i) => card(s, M + (i % 3) * 4.1, TOP + 0.2 + Math.floor(i / 3) * 2.6, 3.85, 2.3, h, b, { num: i + 1, numColor: BLUE, size: 16 }));
}

// 15 CV basics
{
  const s = content("Computer Vision and Image Preprocessing", "Explain that to a computer an image is a grid of numbers: height by width by three colour channels. Image processing changes these numbers to make the next step easier. Our pipeline does three things before OCR: it crops the detected plate with 6 percent padding, converts the colour order, and resizes it to the fixed 64 by 128 input the OCR model expects. The images are from a synthetic test picture drawn by our test code, so no real plate is shown.");
  const imgs = [["scene_mh12ab1234.png", "1. Input image\n640 × 480 × 3 array"], ["crop_mh12ab1234.png", "2. Plate crop\n+ 6% padding"], ["gray_mh12ab1234.png", "3. Grayscale view\n(one channel)"], ["ocrin_mh12ab1234.png", "4. OCR input\nresized to 64 × 128"]];
  imgs.forEach(([f, cap], i) => {
    const x = M + i * 3.1;
    image(s, path.join(ASSET, f), x, TOP + 0.2, 2.8, 2.1, { border: true });
    text(s, cap, { x, y: TOP + 2.4, w: 2.8, h: 0.7, fontSize: 14, align: "center", color: MUTED });
    if (i < 3) arrow(s, x + 2.82, TOP + 1.25, x + 3.08, TOP + 1.25, NAVY);
  });
  bullets(s, [
    [{ text: "Image = array of pixels: ", bold: true }, { text: "height × width × colour channels, values 0–255" }],
    [{ text: "Detector input: ", bold: true }, { text: "image scaled into a 384 × 384 square, keeping its aspect ratio" }],
    [{ text: "OCR input: ", bold: true }, { text: "plate crop resized to 64 × 128 RGB, as the model was trained" }],
  ], { x: M, y: TOP + 3.35, w: CW, h: 1.9, fontSize: 17 });
  source(s, "Images: synthetic test scene drawn by the project's test code (core/tests/synthetic.py); no real vehicle.");
}

// 16 ANPR pipeline
{
  const s = content("The ANPR Pipeline", "Walk through the pipeline left to right, then the second row. The detector finds plates, we crop up to three, the OCR model reads them in one batch, then the text is normalised, checked against the Indian plate grammar and corrected only where a position must hold a digit or a letter. The output, called PlateRead, keeps the raw text, the corrected text, the confidence and the model version, so nothing is lost or changed silently.");
  image(s, path.join(FIG, "fig4.png"), M, TOP + 0.1, CW, 3.0, { alt: "Stages of the recognition pipeline" });
  const n = [["Detect", "Find plate boxes with a confidence score"], ["Read", "OCR reads each crop as a whole"], ["Validate", "Grammar checks the format; fixes look-alikes"], ["Keep evidence", "Raw text, corrections, model version saved"]];
  n.forEach(([h, b], i) => card(s, M + i * 3.07, TOP + 3.4, 2.85, 1.85, h, b, { num: i + 1, size: 14 }));
}

// 17 Detection
{
  const s = content("Plate Detection with YOLO", "Explain one-stage detection: YOLO looks at the whole image once and predicts boxes with a confidence score. Overlapping boxes are measured by intersection over union and duplicates are removed by non-maximum suppression. We use a YOLOv9-tiny model with a 384-pixel input, exported to ONNX with NMS inside the graph, from the open-image-models project. The picture is real output of our pipeline on a synthetic test image: one plate found with score 0.79. This is a demonstration, not an accuracy result.");
  image(s, path.join(ASSET, "detect_mh12ab1234.png"), M, TOP + 0.15, 5.6, 4.2, { border: true, alt: "Detected plate box on a synthetic image" });
  text(s, "Real pipeline output on a synthetic test image (detector score 0.79)", { x: M, y: TOP + 4.45, w: 5.6, h: 0.5, fontSize: 12, color: MUTED, italic: true, align: "center" });
  bullets(s, [
    [{ text: "One-stage detector: ", bold: true }, { text: "one pass predicts boxes and confidence scores" }],
    [{ text: "IoU = ", bold: true }, { text: "area of overlap ÷ area of union of two boxes" }],
    [{ text: "NMS ", bold: true }, { text: "keeps the best box among overlapping ones" }],
    [{ text: "Our model: ", bold: true }, { text: "YOLOv9-tiny [8], 384 px input, NMS in the ONNX graph, score threshold 0.25 [17]" }],
    [{ text: "Runs on CPU ", bold: true }, { text: "through ONNX Runtime; no GPU at the gate" }],
  ], { x: 6.6, y: TOP + 0.2, w: 6.1, h: 5.0, fontSize: 17 });
  source(s, "Sources: [8] Wang et al., 2024 (YOLOv9); [17] open-image-models.");
}

// 18 OCR
{
  const s = content("Optical Character Recognition (OCR)", "Compare the two families. Older OCR segments each character first, so one bad cut spoils the plate. Segmentation-free models read the whole plate: CRNN uses a CNN, a recurrent layer and CTC; LPRNet drops the recurrent layer for speed; compact transformers give similar accuracy with few parameters. Our OCR is fast-plate-ocr's CCT-XS v2 model: it predicts ten character slots, each a choice among 36 characters or a pad symbol. The plate confidence is the weakest slot, so one doubtful character lowers the whole read.");
  card(s, M, TOP + 0.15, 3.9, 2.4, "Segmentation-based", "Cut out each character, then classify it. One bad cut spoils the plate.", { fill: "FDECEA", headColor: RED, size: 15 });
  card(s, M, TOP + 2.8, 3.9, 2.45, "Segmentation-free", "Read the whole plate at once: CRNN + CTC [5], LPRNet [6], compact transformers [7].", { fill: "E8F5EE", headColor: GREEN, size: 15 });
  image(s, path.join(ASSET, "ocrin_mh12ab1234.png"), 4.85, TOP + 0.15, 3.6, 1.8, { border: true, alt: "OCR input image" });
  arrow(s, 6.65, TOP + 2.05, 6.65, TOP + 2.55, NAVY);
  const chars = "MH12AB1234".split("");
  chars.forEach((ch, i) => {
    const x = 4.85 + i * 0.36;
    s.addShape(pres.shapes.RECTANGLE, { x, y: TOP + 2.6, w: 0.34, h: 0.5, fill: { color: WHITE }, line: { color: NAVY, width: 1 } });
    text(s, ch, { x, y: TOP + 2.6, w: 0.34, h: 0.5, fontSize: 15, bold: true, align: "center", valign: "middle" });
  });
  text(s, "10 slots, each one of 36 characters or a pad symbol", { x: 4.85, y: TOP + 3.2, w: 3.6, h: 0.6, fontSize: 13, color: MUTED, align: "center" });
  bullets(s, [
    [{ text: "Model: ", bold: true }, { text: "CCT-XS v2 global model [18]" }],
    [{ text: "Input: ", bold: true }, { text: "64 × 128 RGB plate crop" }],
    [{ text: "Output: ", bold: true }, { text: "10 slots, greedy decoding" }],
    [{ text: "Confidence: ", bold: true }, { text: "weakest slot, so one doubtful character lowers the read" }],
    [{ text: "Why v2: ", bold: true }, { text: "v1 had 9 slots, too few for MH12AB1234" }],
  ], { x: 8.85, y: TOP + 0.2, w: 3.9, h: 5.0, fontSize: 16 });
  source(s, "Sources: [5] Shi et al., 2017; [6] Zherzdev and Gruzdev, 2018; [7] Hassani et al., 2021; [18] fast-plate-ocr.");
}

// 19 Grammar
{
  const s = content("Indian Plate Formats and Grammar", "Show the two legal formats. A standard plate has a state code, an RTO code, up to three series letters and up to four digits. A BH-series plate starts with the year, then BH, four digits and one or two letters. After OCR we normalise the text and check it against these patterns. If it does not fit, we correct look-alike characters by position, at most two, and we record each change. The examples on the right are real outputs of our grammar code.");
  const plate = (x, y, parts) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.6, h: 1.0, rectRadius: 0.08, fill: { color: WHITE }, line: { color: TEXT, width: 2.5 } });
    let px = x + 0.25;
    parts.forEach(([t, lab, w]) => {
      text(s, t, { x: px, y: y + 0.05, w, h: 0.9, fontSize: 30, bold: true, align: "center", valign: "middle", fontFace: "Arial" });
      text(s, lab, { x: px - 0.1, y: y + 1.05, w: w + 0.2, h: 0.35, fontSize: 12, color: MUTED, align: "center" });
      px += w + 0.1;
    });
  };
  text(s, "Standard (state / RTO) [15]", { x: M, y: TOP + 0.05, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  plate(M, TOP + 0.5, [["MH", "state", 1.0], ["12", "RTO", 0.9], ["AB", "series", 1.0], ["1234", "number", 1.95]]);
  text(s, "Bharat (BH) series, since 2021 [14]", { x: M, y: TOP + 2.1, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  plate(M, TOP + 2.55, [["22", "year", 0.9], ["BH", "BH", 1.0], ["1234", "number", 1.95], ["AA", "series", 1.0]]);
  text(s, "Rules: at most two corrections; ambiguous reads stay uncorrected; each change lowers confidence by 0.05 and is recorded; the raw read is never overwritten.",
    { x: M, y: TOP + 4.25, w: 5.6, h: 1.0, fontSize: 14, color: MUTED });
  table(s, [
    ["OCR text", "After grammar", "Recorded change"],
    ["MH 12 AB-1234", "MH12AB1234", "normalised only"],
    ["0D02AB1234", "OD02AB1234", "pos1: 0 → O"],
    ["MH12A81234", "MH12AB1234", "pos6: 8 → B"],
    ["22BH12340A", "invalid format", "goes to Check"],
  ], { x: 6.75, y: TOP + 0.5, w: 5.98, colW: [2.0, 2.0, 1.98], size: 15, headSize: 15 });
  source(s, "Sources: [14] MoRTH, 2021; [15] CMVR 1989, Rules 50–51. Examples: output of the project's grammar module.");
}

// 20 Tracking and voting
{
  const s = content("Video: Tracking and Character Voting", "On live video the same plate appears in many frames. The worker keeps only the newest frame so it never falls behind, detects on every third frame, and follows each plate with a ByteTrack-style tracker. It keeps the best few crops of each vehicle and combines their reads by voting at each character position. Disagreement lowers the confidence: three reads that agree at 0.9 give 0.9, but two out of three give at most 0.6, which is below the 0.80 threshold, so the result is Check.");
  const st = ["Latest frame", "Detect (every 3rd frame)", "Track (ByteTrack-style) [9]", "Best K crops", "Vote per character", "One entry per vehicle"];
  st.forEach((t, i) => {
    const x = M + i * 2.05;
    box(s, x, TOP + 0.3, 1.85, 1.1, t, { size: 14, bold: true, fill: i === 5 ? "E8F5EE" : TINT, line: i === 5 ? GREEN : NAVY });
    if (i < 5) arrow(s, x + 1.86, TOP + 0.85, x + 2.04, TOP + 0.85, NAVY);
  });
  table(s, [
    ["Case", "Reads of one vehicle", "Voted confidence", "Result"],
    ["All agree", "3 of 3 reads agree at 0.9", "0.9", { text: "can Allow", options: { color: GREEN, bold: true } }],
    ["Disagreement", "2 of 3 reads agree", "at most 0.6 (below 0.80)", { text: "Check", options: { color: AMBER, bold: true } }],
  ], { x: M, y: TOP + 2.0, w: CW, colW: [2.3, 4.5, 3.4, 1.93], size: 16, headSize: 15 });
  text(s, "A track is read when it has K good crops, when it is lost, or 1.5 s after first sighting, so the result reaches the guard within the 2-second target.",
    { x: M, y: TOP + 4.0, w: CW, h: 1.0, fontSize: 16, color: MUTED });
  source(s, "Source: [9] Zhang et al., 2022 (ByteTrack).");
}

// 21 Tech stack
{
  const s = content("Technology Stack", "Present the stack by layer. Recognition is Python with OpenCV and ONNX Runtime. The backend is FastAPI with SQLAlchemy and Alembic migrations. PostgreSQL stores everything, with the pg_trgm extension for fuzzy search. The frontend is React and TypeScript with Material UI. Deployment uses Docker Compose and Caddy for HTTPS. Quality is enforced with pytest, ruff and GitHub Actions on every change.");
  const L = [
    ["Recognition", "Python 3.12 · OpenCV · NumPy · ONNX Runtime · YOLOv9-t · fast-plate-ocr CCT-XS"],
    ["Backend", "FastAPI · Pydantic · SQLAlchemy 2 · Alembic · Argon2id"],
    ["Database", "PostgreSQL 16 with pg_trgm (trigram fuzzy search)"],
    ["Frontend", "React 19 · TypeScript (strict) · Vite · MUI · TanStack Query · Recharts · Server-Sent Events"],
    ["Deployment", "Docker Compose · Caddy 2 (local HTTPS) · Windows scheduled tasks"],
    ["Quality", "pytest · ruff · GitHub Actions CI · pip-audit · npm audit"],
  ];
  L.forEach(([h, b], i) => card(s, M + (i % 2) * 6.15, TOP + 0.15 + Math.floor(i / 2) * 1.75, 5.9, 1.55, h, b, { num: i + 1, size: 15 }));
}

// ================================================================ SECTION 3
addSection("Technology, architecture and implementation");

// 22 Why
{
  const s = content("Why These Technologies", "Justify each choice with the project's needs. The gate laptop has no GPU, so ONNX Runtime on the CPU is the deciding factor, and small models like YOLOv9-tiny and CCT-XS keep it fast. Typed Python and TypeScript catch errors early. PostgreSQL's trigram index lets the admin find a misread plate. Server-Sent Events are enough because live updates only flow from server to screen. Everything is free and open-source, and the AGPL licence is compatible with every component.");
  table(s, [
    ["Choice", "Project need it meets"],
    ["ONNX Runtime on CPU", "Gate laptop has no GPU; one portable model format for detector and OCR"],
    ["YOLOv9-tiny + CCT-XS", "Small, fast models that run in real time on a CPU"],
    ["FastAPI + Pydantic", "Typed request validation; rules testable without HTTP"],
    ["PostgreSQL + pg_trgm", "Reliable records; trigram index finds misread plates (fuzzy search)"],
    ["Server-Sent Events", "Live updates flow one way (server to screen); simpler than WebSockets"],
    ["React + TypeScript", "Typed, component-based guard and admin screens"],
    ["Docker Compose + Caddy", "One command starts the system; HTTPS on the LAN without internet"],
    ["Open source (AGPL-3.0)", "No licence cost; compatible with Ultralytics and all other components"],
  ], { x: M, y: TOP + 0.15, w: CW, colW: [3.6, 8.53], size: 15, headSize: 15 });
}

// 23 Architecture
{
  const s = content("High-Level System Architecture", "Explain the architecture: a modular monolith with one separate inference worker. With one camera and a four-person team, one API process is easier to run and debug than microservices. The worker reads the camera and posts one read per vehicle. The API holds the decision and all business rules. Both share the anpr_core package, so the accuracy we report comes from the same code that runs at the gate.");
  image(s, path.join(FIG, "fig3.png"), M, TOP, 6.9, 5.5, { align: "left", alt: "High-level system architecture" });
  bullets(s, [
    [{ text: "Modular monolith ", bold: true }, { text: "+ one inference worker" }],
    [{ text: "anpr_core ", bold: true }, { text: "shared by API, worker and evaluation" }],
    [{ text: "Decision only in the backend; ", bold: true }, { text: "worker and UI never decide" }],
    [{ text: "Caddy ", bold: true }, { text: "serves the frontend and HTTPS" }],
    [{ text: "All on one laptop ", bold: true }, { text: "in the guard cabin" }],
  ], { x: 7.85, y: TOP + 0.5, w: 4.9, h: 4.8, fontSize: 17 });
}

// 24 Data flow
{
  const s = content("Data Flow for One Vehicle Passage", "Follow one vehicle through the system. The camera frame is read by the worker, which detects, tracks, votes and posts one read. The API re-checks the format, runs the decision, saves the entry and the plate crop, and pushes an event to the guard's screen within about two seconds. On Check the guard acts, and every action is written to the audit log.");
  const steps = [
    ["Camera frame", "USB, RTSP or video file"], ["Worker", "detect, track, vote"], ["POST read", "/api/worker/entries"], ["Decision", "Allow or Check + reason"],
    ["Save", "entry + plate crop in PostgreSQL"], ["Live push", "Server-Sent Event"], ["Guard screen", "card with icon and text"], ["Guard action", "purpose, outcome or correction; audited"],
  ];
  steps.forEach(([h, b], i) => {
    const row = Math.floor(i / 4), col = row === 0 ? i : 7 - i;
    const x = M + col * 3.12, y = TOP + 0.4 + row * 2.6;
    card(s, x, y, 2.75, 1.75, h, b, { num: i + 1, numColor: i === 3 ? AMBER : NAVY, size: 14 });
    if (i < 3) arrow(s, x + 2.77, y + 0.88, x + 3.1, y + 0.88, NAVY);
    if (i >= 4 && i < 7) arrow(s, x - 0.02, y + 0.88, x - 0.35, y + 0.88, NAVY);
  });
  arrow(s, M + 3 * 3.12 + 1.37, TOP + 2.17, M + 3 * 3.12 + 1.37, TOP + 2.98, NAVY);
}

// 25 Decision flowchart
{
  const s = content("Allow/Check Decision Logic", "Explain the flowchart top to bottom. A repeat of the same plate inside the duplicate window returns the existing entry. Then each check in order: was a plate read, is the format valid, is the confidence above the threshold, is there an exact match, is the vehicle active and not expired. Any 'no' gives Check with its own reason code. Only when all pass is the result Allow. A Check entry waits for the guard; if nobody acts in 10 minutes it is marked unresolved.");
  const q = [["Plate\nread?", "UNREADABLE"], ["Format\nvalid?", "INVALID_FORMAT"], ["Confidence\n≥ 0.80?", "LOW_CONFIDENCE"],
    ["Exact match\nregistered?", "NOT_REGISTERED"], ["Active and\nnot expired?", "BLOCKED / INACTIVE / EXPIRED"]];
  const dw = 1.72, gap = 0.22, y = TOP + 0.35, dh = 1.5;
  box(s, M, y + 0.3, 1.1, 0.9, "Read\narrives", { size: 14, bold: true });
  q.forEach(([t, reason], i) => {
    const x = M + 1.3 + i * (dw + gap);
    arrow(s, x - gap, y + dh / 2, x, y + dh / 2, NAVY);
    s.addShape(pres.shapes.DIAMOND, { x, y, w: dw, h: dh, fill: { color: "FEF9E7" }, line: { color: AMBER, width: 1.5 } });
    text(s, t, { x, y, w: dw, h: dh, fontSize: 14, bold: true, align: "center", valign: "middle" });
    text(s, "yes", { x: x + dw - 0.05, y: y + dh / 2 - 0.35, w: 0.4, h: 0.3, fontSize: 12, color: GREEN, bold: true });
    arrow(s, x + dw / 2, y + dh, x + dw / 2, y + dh + 0.55, AMBER);
    text(s, "no", { x: x + dw / 2 + 0.08, y: y + dh + 0.1, w: 0.4, h: 0.3, fontSize: 12, color: AMBER, bold: true });
    box(s, x - 0.02, y + dh + 0.6, dw + 0.04, 0.95, "CHECK\n" + reason, { size: 12, bold: true, fill: "FEF5E0", line: AMBER, color: TEXT });
  });
  const ax = M + 1.3 + 5 * (dw + gap);
  arrow(s, ax - gap, y + dh / 2, ax, y + dh / 2, NAVY);
  box(s, ax, y + 0.25, W - M - ax, 1.0, "ALLOW", { size: 18, bold: true, fill: "E8F5EE", line: GREEN, color: GREEN });
  card(s, M, TOP + 3.65, 3.85, 1.6, "Duplicate first", "Same plate inside the duplicate window returns the existing entry", { size: 13 });
  card(s, M + 4.1, TOP + 3.65, 3.85, 1.6, "Fail to Check", "Any exception gives Check SYSTEM_ERROR, never Allow", { size: 13, fill: "FEF5E0", headColor: AMBER });
  card(s, M + 8.2, TOP + 3.65, 3.93, 1.6, "Guard-typed plate", "Skips format and confidence checks; still needs an exact, active match", { size: 13 });
}

// 26 Database
{
  const s = content("Database Design", "Describe the main tables. Entries is the heart of the database: one row per vehicle passage. It keeps the raw OCR text, the automatic correction and the guard's correction in separate columns, so nothing is overwritten, and it stores the model version. Registered vehicles have a status and validity date. A trigram index on plates powers fuzzy search. Every schema change goes through versioned Alembic migrations.");
  image(s, path.join(FIG, "fig5.png"), M, TOP - 0.05, 7.0, 5.55, { align: "left", alt: "Entity-relationship diagram" });
  bullets(s, [
    [{ text: "entries: ", bold: true }, { text: "one row per passage; raw, auto-corrected and guard-corrected plates kept separately" }],
    [{ text: "model_version ", bold: true }, { text: "on every entry, so results trace to their models" }],
    [{ text: "Unique track_key: ", bold: true }, { text: "a retried worker post cannot create a second entry" }],
    [{ text: "registered_vehicles: ", bold: true }, { text: "unique normalised plate, status, validity date" }],
    [{ text: "pg_trgm index ", bold: true }, { text: "for fuzzy search of misread plates" }],
    [{ text: "audit_log: ", bold: true }, { text: "append-only, before and after values" }],
    [{ text: "Alembic migrations ", bold: true }, { text: "for every schema change" }],
  ], { x: 7.85, y: TOP + 0.1, w: 4.88, h: 5.3, fontSize: 14 });
}

// 27b API
{
  const s = content("Backend API Design", "The FastAPI backend exposes a REST API under /api. Group the routes for the audience: authentication and users, vehicles and import, entries and the guard's actions, reports and the audit log, and the worker routes, which accept only the worker's secret token. Every route checks the role on the server and denies by default, and a test enumerates all routes to prove it. Live updates reach the guard screen through Server-Sent Events: a new entry, an update, and camera status; a ping every 20 seconds keeps the stream open.");
  table(s, [
    ["Route group", "Examples", "Role"],
    ["Authentication and users", "POST /auth/login · GET /auth/me · GET, POST /users", "Public / Admin"],
    ["Registered vehicles", "GET, POST /vehicles · POST /vehicles/import?dry_run=true", "Admin"],
    ["Recognition and entries", "POST /recognitions · GET /entries · PATCH /entries/{id}/plate · POST /entries/{id}/resolve", "Guard"],
    ["Images", "GET /entries/{id}/crop (login required, every view audited)", "Guard"],
    ["Reports and audit", "GET /reports/daily · /reports/hourly · /reports/purposes · GET /audit", "Admin"],
    ["Worker", "POST /worker/entries · POST /worker/heartbeat (secret token)", "Worker"],
  ], { x: M, y: TOP + 0.1, w: 8.3, colW: [2.4, 4.6, 1.3], size: 12, headSize: 13 });
  card(s, 9.15, TOP + 0.1, 3.58, 3.15, "Live events (SSE)", ["entry.created: new Allow/Check card", "entry.updated: correction or outcome", "camera.status: offline banner", "ping every 20 s"], { size: 13, headSize: 16 });
  card(s, 9.15, TOP + 3.45, 3.58, 1.8, "Deny by default", "Role checked on every route; a test enumerates all routes", { size: 12, headSize: 16, fill: "FEF5E0", headColor: AMBER });
}

// 27c UI
{
  const s = content("User Interface: Guard Screen and Admin Dashboard", "The guard screen is designed to be read from about one metre, and colour is never the only signal: every card has an icon and a word. Allow is a large green card with a tick; Check is amber with a warning sign, a two-tone alert sound and the visitor form. The mock-up on the left uses a made-up demo plate. The admin dashboard is a set of pages for entries, vehicles, reports, users, settings and the audit log; admin pages load on demand so the guard screen stays small and fast.");
  // guard screen mock-up (made-up demo plate)
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: TOP + 0.1, w: 6.2, h: 5.15, rectRadius: 0.08, fill: { color: WHITE }, line: { color: "CBD5E1", width: 1.5 }, objectName: "guard screen mock-up" });
  text(s, "Guard screen  /guard", { x: M + 0.25, y: TOP + 0.2, w: 4, h: 0.35, fontSize: 13, color: MUTED });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M + 0.25, y: TOP + 0.6, w: 5.7, h: 2.3, rectRadius: 0.08, fill: { color: "FEF5E0" }, line: { color: AMBER, width: 3 } });
  s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: M + 0.5, y: TOP + 0.85, w: 0.8, h: 0.7, fill: { color: AMBER }, line: { color: AMBER } });
  text(s, "!", { x: M + 0.5, y: TOP + 0.95, w: 0.8, h: 0.6, fontSize: 24, bold: true, color: WHITE, align: "center", valign: "middle" });
  text(s, "CHECK", { x: M + 1.5, y: TOP + 0.8, w: 3, h: 0.8, fontSize: 40, bold: true, color: AMBER, valign: "middle", fontFace: "Arial" });
  s.addShape(pres.shapes.RECTANGLE, { x: M + 0.5, y: TOP + 1.75, w: 2.9, h: 0.65, fill: { color: WHITE }, line: { color: TEXT, width: 2 } });
  text(s, "TN09BC4321", { x: M + 0.5, y: TOP + 1.75, w: 2.9, h: 0.65, fontSize: 24, bold: true, align: "center", valign: "middle", fontFace: "Arial" });
  text(s, "Not registered (visitor)\n10:42", { x: M + 3.6, y: TOP + 1.7, w: 2.3, h: 0.8, fontSize: 14, color: TEXT });
  text(s, "Purpose of visit", { x: M + 0.25, y: TOP + 3.1, w: 3, h: 0.35, fontSize: 13, color: MUTED });
  ["Delivery", "Department visit", "Event"].forEach((t, i) => pill(s, M + 0.25 + i * 1.85, TOP + 3.5, 1.7, t, i === 0 ? BLUE : GREY));
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M + 0.25, y: TOP + 4.2, w: 2.7, h: 0.7, rectRadius: 0.08, fill: { color: GREEN }, line: { color: GREEN } });
  text(s, "✓  Allowed", { x: M + 0.25, y: TOP + 4.2, w: 2.7, h: 0.7, fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M + 3.25, y: TOP + 4.2, w: 2.7, h: 0.7, rectRadius: 0.08, fill: { color: WHITE }, line: { color: RED, width: 2 } });
  text(s, "✕  Turned away", { x: M + 3.25, y: TOP + 4.2, w: 2.7, h: 0.7, fontSize: 18, bold: true, color: RED, align: "center", valign: "middle" });
  text(s, "Mock-up with a made-up demo plate", { x: M, y: TOP + 5.3, w: 6.2, h: 0.3, fontSize: 11, italic: true, color: GREY, align: "center" });
  bullets(s, [
    [{ text: "Readable from about 1 m; ", bold: true }, { text: "colour plus icon plus word" }],
    [{ text: "Check: ", bold: true }, { text: "alert sound, visitor purpose, plate correction" }],
    [{ text: "Queue: ", bold: true }, { text: "a new Check never replaces an unresolved one" }],
    [{ text: "Stale or camera-offline banner ", bold: true }, { text: "when live updates stop" }],
  ], { x: 7.15, y: TOP + 0.15, w: 5.58, h: 2.6, fontSize: 15 });
  text(s, "Admin dashboard pages", { x: 7.15, y: TOP + 2.95, w: 5.5, h: 0.4, fontSize: 18, bold: true, color: NAVY, fontFace: THEME.headFontFace });
  ["Entries: search, detail, audit trail", "Vehicles: add, edit, block, import", "Reports: daily, hourly, purposes", "Users · Settings · Audit log"].forEach((t, i) =>
    box(s, 7.15 + (i % 2) * 2.84, TOP + 3.45 + Math.floor(i / 2) * 0.95, 2.7, 0.8, t, { size: 13 }));
}

// 27 Use cases
{
  const s = content("Use Case Design", "Present the three actors. The guard works on the live screen: sees Allow or Check, corrects plates, records visitors and adds manual entries, and sees only today's entries. The admin does everything the guard can, plus vehicles, users, settings, search, reports and the audit log. The camera worker is a system actor with a secret token that can only post reads and heartbeats.");
  image(s, path.join(FIG, "fig8.png"), M, TOP, 7.4, 5.45, { align: "left", alt: "UML use case diagram" });
  card(s, 8.35, TOP + 0.1, 4.38, 1.6, "Guard", "Live Allow/Check, visitor purpose, plate correction, manual entry; sees today's entries only", { size: 14 });
  card(s, 8.35, TOP + 1.9, 4.38, 1.6, "Admin", "All guard actions plus vehicles, import, search, reports, users, settings, audit log", { size: 14 });
  card(s, 8.35, TOP + 3.7, 4.38, 1.6, "Camera worker", "System actor with a secret token: posts reads and heartbeats only", { size: 14 });
}

// 28 Methodology
{
  const s = content("Implementation Methodology", "Explain the six steps in the order data flows. Data collection with permission at the gate plus public datasets. Preprocessing: crop, pad, resize. Detection with YOLO. Recognition with the OCR model. Post-processing: normalising, grammar check, look-alike correction, voting and confidence gating. Finally database integration: the decision service saves an entry with every piece of evidence. We built it iteratively: first a working single-photo version, then video, then administration.");
  const st = [
    ["Data collection", "Gate images (with permission) + licensed public datasets; labels for box and text"],
    ["Preprocessing", "Scale to 384 px for detection; crop + 6% padding; resize to 64 × 128 for OCR"],
    ["Plate detection", "YOLOv9-tiny in ONNX; up to 3 plates per image"],
    ["Character recognition", "CCT-XS OCR reads crops in one batch; per-character confidence"],
    ["Post-processing", "Normalise, grammar check, look-alike correction, voting, confidence gate"],
    ["Database integration", "Decision service saves entry, crop, reason and model version; live push"],
  ];
  st.forEach(([h, b], i) => {
    const row = Math.floor(i / 3), col = row === 0 ? i : 5 - i;
    const x = M + col * 4.1, y = TOP + 0.15 + row * 2.6;
    card(s, x, y, 3.85, 2.3, h, b, { num: i + 1, size: 14 });
    if (row === 0 && col < 2) arrow(s, x + 3.87, y + 1.15, x + 4.08, y + 1.15, NAVY);
    if (row === 1 && col < 2) arrow(s, x + 4.08, y + 1.15, x + 3.87, y + 1.15, NAVY);
  });
  arrow(s, M + 2 * 4.1 + 1.92, TOP + 2.46, M + 2 * 4.1 + 1.92, TOP + 2.74, NAVY);
}

// 29 Dataset
{
  const s = content("Dataset Strategy and Data Leakage", "Data decides accuracy, so we are careful with it. We use our own gate images, collected with the college's permission, and public datasets whose licences allow use. Images are labelled with the plate box and the exact text. The split is by plate: no vehicle appears in both training and test data. A locked test set of gate images from separate days is never used for training or tuning. We found that the public NPDS dataset contains augmented copies of the same photos in its train and test splits; research shows such near-duplicates inflate results.");
  box(s, M, TOP + 0.3, 2.9, 1.1, "Gate images\n(with permission)", { size: 15, bold: true });
  box(s, M, TOP + 1.7, 2.9, 1.1, "Public datasets\n(licence checked) [19]", { size: 15, bold: true });
  arrow(s, M + 2.95, TOP + 0.85, 4.1, TOP + 1.55, NAVY); arrow(s, M + 2.95, TOP + 2.25, 4.1, TOP + 1.65, NAVY);
  box(s, 4.15, TOP + 1.0, 2.5, 1.2, "Label: box +\nexact text", { size: 15, bold: true });
  arrow(s, 6.67, TOP + 1.6, 7.2, TOP + 1.6, NAVY);
  box(s, 7.25, TOP + 1.0, 2.3, 1.2, "Group by\nplate", { size: 15, bold: true });
  const parts = [["Train", TINT, NAVY], ["Validation", TINT, NAVY], ["Locked test", "FEF5E0", AMBER]];
  parts.forEach(([t, f, l], i) => {
    arrow(s, 9.57, TOP + 1.6, 10.1, TOP + 0.5 + i * 1.1, NAVY);
    box(s, 10.15, TOP + 0.1 + i * 1.1, 2.58, 0.8, t, { size: 15, bold: true, fill: f, line: l });
  });
  card(s, M, TOP + 3.4, 5.9, 1.85, "Plate-disjoint split", "No vehicle in both training and test data; the locked test set (separate days) is never used for training or tuning.", { size: 15 });
  card(s, M + 6.2, TOP + 3.4, 5.93, 1.85, "Leakage found in NPDS", "Augmented copies of the same photos appear in both its train and test splits. Near-duplicates inflate results [12].", { fill: "FEF5E0", headColor: AMBER, size: 15 });
  source(s, "Sources: [12] Laroca et al., 2023; [19] NPDS dataset (CC BY 4.0).");
}

// 30 Training plan
{
  const s = content("Model Training and Fine-Tuning Plan", "This slide is our plan, not a finished result. The working system currently uses pretrained models, which gives us a baseline. Next we fine-tune the detector with Ultralytics YOLO and the OCR model with fast-plate-ocr on free GPU notebooks, export both to ONNX and register them in the model manifest, so the application uses them without code changes. Finally we calibrate the confidence threshold on a coverage-versus-accuracy curve so that wrong Allows stay near zero.");
  pill(s, M, TOP + 0.05, 2.6, "PLANNED / IN PROGRESS", AMBER);
  const st = [["Pretrained baseline", "Current models measured on the locked test set"], ["Fine-tune detector", "Ultralytics YOLO on Kaggle / Colab GPUs"], ["Fine-tune OCR", "fast-plate-ocr on Indian plate crops"],
    ["Export to ONNX", "Add to the model manifest; no code change"], ["Calibrate threshold", "Coverage vs accuracy; keep wrong Allows near zero"]];
  st.forEach(([h, b], i) => {
    const x = M + i * 2.45;
    card(s, x, TOP + 0.75, 2.25, 2.7, h, b, { num: i + 1, numColor: i === 0 ? NAVY : AMBER, size: 14, headSize: 15 });
    if (i < 4) arrow(s, x + 2.26, TOP + 2.1, x + 2.44, TOP + 2.1, NAVY);
  });
  bullets(s, [
    "Compare pretrained vs fine-tuned on the same locked test set",
    "Report two-row plates as a separate slice",
    "Each saved entry records which model version produced it",
  ], { x: M, y: TOP + 3.8, w: CW, h: 1.4, fontSize: 17 });
}

// ================================================================ SECTION 4
addSection("Testing, planning and outcomes");

// 31 Deployment and security
{
  const s = content("Deployment and Security by Design", "The whole system runs on one Windows laptop in the guard cabin. PostgreSQL, the API and Caddy run in Docker Compose; the worker runs natively because Docker on Windows cannot pass a USB webcam into a container. Plate numbers, times and images are personal data, so security is designed in: hashed passwords, secure session cookies, role checks on every route, HTTPS, image retention limits, an audit log and no external lookups.");
  image(s, path.join(FIG, "fig9.png"), M, TOP, 6.2, 5.5, { align: "left", alt: "Deployment topology" });
  bullets(s, [
    "Argon2id password hashes; login rate limiting",
    "HttpOnly, Secure, SameSite=Strict session cookies",
    "Role checked on the server for every route; deny by default",
    "HTTPS on the LAN through Caddy",
    "Plate images: random names, login required, deleted after 30 days",
    "Audit log of logins, searches, image views, corrections",
    "No VAHAN or other external lookups; data stays on campus",
  ], { x: 7.1, y: TOP + 0.2, w: 5.63, h: 5.2, fontSize: 16 });
}

// 32 Testing
{
  const s = content("Testing Strategy", "Explain the testing levels. Unit tests cover every branch of the decision rule, the grammar and the voting. Integration tests run the API against a real PostgreSQL database and the real ONNX models. A special test enumerates every route and checks the role, so no admin route is left open. All of it runs in GitHub Actions on every change, with linting and dependency audits. The suite currently has 350 automated tests; they prove the logic is right, but they do not measure accuracy on real plates.");
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: TOP + 0.15, w: 3.6, h: 2.6, rectRadius: 0.08, fill: { color: NAVY }, line: { color: NAVY } });
  text(s, "350", { x: M, y: TOP + 0.3, w: 3.6, h: 1.4, fontSize: 66, bold: true, color: WHITE, align: "center", valign: "middle", fontFace: THEME.headFontFace });
  text(s, "automated tests\n(pytest, run in CI on every change)", { x: M, y: TOP + 1.7, w: 3.6, h: 0.9, fontSize: 15, color: "CBD5E1", align: "center" });
  const lv = [["Unit tests", "Every decision branch, grammar rules, voting, tracking"], ["Integration tests", "API with real PostgreSQL 16 and real ONNX models"], ["Security tests", "Route enumeration: role checked on every route; login limits"], ["Continuous integration", "GitHub Actions: tests, ruff, frontend build, pip-audit, npm audit"]];
  lv.forEach(([h, b], i) => card(s, 4.5, TOP + 0.15 + i * 1.3, 8.23, 1.15, h, b, { size: 14, headSize: 16 }));
  text(s, "Example: a guard calling an admin-only route must get HTTP 403; an exception inside the decision must give Check SYSTEM_ERROR, never Allow.",
    { x: M, y: TOP + 3.0, w: 3.6, h: 2.3, fontSize: 14, color: MUTED });
}

// 33 Metrics
{
  const s = content("Evaluation Metrics", "These are the metrics we will report on the locked test set. Detection precision, recall and average precision at an IoU of 0.5. OCR exact match and character error rate on correct crops. End-to-end exact match with and without the grammar. And the most important safety metric: accepted and wrong, the share of reads the system would accept that are actually wrong. Be clear that accuracy results are not yet available; they come after the test set is built and the models are fine-tuned.");
  table(s, [
    ["Metric", "Definition", "Why it matters"],
    ["Precision / Recall", "TP ÷ (TP + FP)  /  TP ÷ (TP + FN)", "Missed and false plate detections"],
    ["AP@0.5", "Average precision with IoU ≥ 0.5", "Standard detection quality"],
    ["OCR exact match", "Share of crops read completely correctly", "Plate must match exactly"],
    ["Character error rate", "Edit distance ÷ number of characters", "How close wrong reads are"],
    ["End-to-end exact match", "Correct plate from the full image, with and without grammar", "What the gate actually sees"],
    [{ text: "Accepted and wrong", options: { bold: true, color: RED } }, "Reads above the threshold that are wrong", { text: "Safety: must stay near zero", options: { bold: true } }],
    ["Sent to Check", "Share of reads below the threshold or invalid", "Guard workload"],
  ], { x: M, y: TOP + 0.1, w: CW, colW: [2.9, 5.2, 4.03], size: 15, headSize: 15 });
  pill(s, M, 6.45, 4.6, "ACCURACY RESULTS: TO BE MEASURED", AMBER);
}

// 34 Performance
{
  const s = content("Performance: Processing Speed on a CPU Laptop", "These are measured results. We ran the real worker loop on a laptop with an Intel Core i5-10300H, using ONNX Runtime on the CPU and the pretrained models. With one thread it processed 24.8 frames per second, about five times our target of 5. Two threads are recommended: nearly the best speed while leaving cores free for the camera and browser. Caveat: the input was a synthetic video, so we will repeat this on recorded gate video.");
  s.addChart(pres.charts.BAR, [{ name: "Processed frames per second", labels: ["1 thread", "2 threads", "4 threads", "Default"], values: [24.8, 34.0, 36.9, 29.2] }], {
    x: M, y: TOP + 0.1, w: 7.2, h: 5.1, barDir: "col", chartColors: [HEX.accent5], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFontSize: 14, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt", showTitle: true, title: "Processed frames per second (target: 5)",
    titleFontSize: 16, titleColor: HEX.dk1, titleFontFace: "+mn-lt", catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 14,
    valAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E5E7EB", size: 0.5 },
    catGridLine: { style: "none" }, showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 40,
  });
  bullets(s, [
    [{ text: "Machine: ", bold: true }, { text: "Intel Core i5-10300H, 4 cores; ONNX Runtime 1.32, CPU" }],
    [{ text: "Input: ", bold: true }, { text: "synthetic 1280 × 720, 25 fps video, 10 cars, detection on every frame" }],
    [{ text: "Detection ", bold: true }, { text: "is the slowest stage; decoding 3 ms, tracking under 1 ms" }],
    [{ text: "Two threads ", bold: true }, { text: "recommended" }],
    [{ text: "To repeat ", bold: true }, { text: "on recorded gate video" }],
  ], { x: 8.2, y: TOP + 0.3, w: 4.53, h: 4.9, fontSize: 16 });
  source(s, "Measured with the project's gate-bench tool on the pretrained FP32 models.");
}

// 35 Challenges
{
  const s = content("Expected Challenges and Mitigations", "Name the main risks and how we handle each. Varied Indian plates: grammar and fine-tuning. Two-row plates: measure them separately and add a layout step if needed. Angle and blur: camera placement within 30 degrees, best-crop selection and voting. Data leakage: plate-disjoint splits. A wrong Allow: exact matching, a confidence threshold and fail-to-Check. Privacy: offline operation, retention and audit.");
  table(s, [
    ["Challenge", "Mitigation"],
    ["Varied fonts and layouts of Indian plates; BH series", "Indian plate grammar; fine-tuning on Indian images"],
    ["Two-row plates", "Measure as a separate slice; add a layout step if needed"],
    ["Angled, blurred or dirty plates", "Camera within about 30°; best-crop selection; multi-frame voting"],
    ["Inflated accuracy from data leakage", "Plate-disjoint splits; locked test set from separate days"],
    ["A wrong Allow", "Exact match only; confidence threshold; any error gives Check"],
    ["Camera or network failure", "Offline banner, stale-screen marker, worker queue with retries"],
    ["Privacy of plate data", "Offline operation, 30-day image retention, role checks, audit log"],
  ], { x: M, y: TOP + 0.15, w: CW, colW: [5.3, 6.83], size: 15, headSize: 15 });
}

// 36 Timeline
{
  const s = content("Project Timeline and Milestones", "We follow an iterative and incremental model over 17 weeks. Point out the two milestones: a working single-photo version, the MVP, at week 4, and the feature freeze at week 14. Testing runs continuously throughout. Each phase ends with a working system, so a delay in one area, such as data labelling, does not stop the whole project.");
  const phases = [["Requirements and design", 1, 3], ["Recognition and backend core (MVP)", 1, 4], ["Data collection and labelling", 2, 6], ["Evaluation and fine-tuning", 5, 8],
    ["Video worker, tracking, voting", 9, 10], ["Live camera, alerts, HTTPS", 11, 12], ["Admin search, reports, audit", 13, 14], ["Hardening, deployment, pilot", 15, 16], ["Documentation and report", 16, 17]];
  const lx = M, lw = 3.6, gx = M + lw, gw = CW - lw, wk = gw / 17, y0 = TOP + 0.5, rh = 0.46;
  for (let k = 1; k <= 17; k++) text(s, String(k), { x: gx + (k - 1) * wk, y: TOP + 0.1, w: wk, h: 0.35, fontSize: 12, color: MUTED, align: "center" });
  text(s, "Week", { x: lx, y: TOP + 0.1, w: lw, h: 0.35, fontSize: 12, color: MUTED });
  phases.forEach(([t, a, b], i) => {
    const y = y0 + i * rh;
    if (i % 2 === 0) s.addShape(pres.shapes.RECTANGLE, { x: lx, y, w: CW, h: rh, fill: { color: TINT }, line: { color: TINT } });
    text(s, t, { x: lx + 0.1, y, w: lw - 0.1, h: rh, fontSize: 14, valign: "middle" });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: gx + (a - 1) * wk + 0.03, y: y + 0.1, w: (b - a + 1) * wk - 0.06, h: rh - 0.2, rectRadius: 0.05, fill: { color: i === 3 ? AMBER : BLUE }, line: { color: i === 3 ? AMBER : BLUE } });
  });
  const ms = [[4, "MVP: single-photo gate flow"], [14, "Feature freeze"]];
  ms.forEach(([k, t]) => {
    const x = gx + k * wk;
    s.addShape(pres.shapes.LINE, { x, y: y0 - 0.05, w: 0, h: phases.length * rh + 0.1, line: { color: RED, width: 2, dashType: "dash" } });
    text(s, t, { x: x - 1.6, y: y0 + phases.length * rh + 0.1, w: 3.2, h: 0.35, fontSize: 13, bold: true, color: RED, align: "center" });
  });
  text(s, "Testing runs continuously in CI throughout all 17 weeks.", { x: M, y: 6.55, w: 8, h: 0.4, fontSize: 14, color: MUTED, italic: true });
}

// 37 Work distribution and status
{
  const s = content("Work Distribution and Current Status", "The team split the work into four areas so we could work in parallel, with everyone sharing data labelling. Then give an honest status. Implemented and tested: the recognition pipeline with pretrained models, the decision service, the API, the guard and admin screens, the video worker and live camera, security and deployment scripts. In progress: labelling, fine-tuning and the accuracy evaluation. Planned: the pilot with the guards.");
  const areas = [["Data and evaluation", "Data collection, labelling, plate-disjoint split, evaluation harness"], ["Detection and video", "Plate detector, tracker, best-crop buffer, video worker"],
    ["OCR and Indian grammar", "OCR model, normalisation, grammar, look-alike correction, voting"], ["Backend and web app", "API, decision service, database, guard and admin screens, deployment"]];
  areas.forEach(([h, b], i) => card(s, M + (i % 2) * 3.65, TOP + 0.15 + Math.floor(i / 2) * 2.6, 3.45, 2.4, h, b, { num: i + 1, size: 14, headSize: 15 }));
  const st = [["Implemented and tested", "Pipeline (pretrained models), decision, API, guard and admin UI, video worker, live camera, security, deployment scripts", GREEN, "E8F5EE"],
    ["In progress", "Data labelling, fine-tuning, accuracy evaluation on the locked test set", AMBER, "FEF5E0"],
    ["Planned", "Pilot with the guards; results added to the report", BLUE, TINT]];
  st.forEach(([h, b, c, f], i) => card(s, 8.15, TOP + 0.15 + i * 1.75, 4.58, 1.6, h, b, { fill: f, headColor: c, size: 13, headSize: 15 }));
}

// 38 Outcomes and future scope
{
  const s = content("Expected Outcomes and Future Scope", "Summarise what the project delivers: a working gate system, an honest accuracy evaluation, documentation and open-source code. The same system suits other controlled entrances such as hostels, parking areas and office campuses. Future work: learning from guard corrections, better handling of two-row and angled plates, bikes and night-time, more cameras and the exit gate, and testing on low-power edge devices.");
  card(s, M, TOP + 0.15, 3.85, 5.1, "Expected deliverables", ["Working offline gate system", "Accuracy report: pretrained vs fine-tuned", "Project report, guides and model cards", "Source code (AGPL-3.0)"], { fill: "E8F5EE", headColor: GREEN, size: 15 });
  card(s, M + 4.1, TOP + 0.15, 3.85, 5.1, "Practical applications", ["Campus and college gates", "Hostel and residential entrances", "Parking areas", "Office and institutional campuses"], { size: 15 });
  card(s, M + 8.2, TOP + 0.15, 3.93, 5.1, "Future scope", ["Retrain OCR from guard corrections", "Perspective correction; two-row layout step", "Bikes, night-time, exit gate, more cameras", "Low-power edge devices (Raspberry Pi 5, Jetson)"], { fill: TINT, headColor: BLUE, size: 15 });
}

// 39 References
{
  const s = content("References", "These are the sources cited on the slides, numbered as they appear. Research results quoted on the slides are the authors' own reported results. The full reference list is in the project report.");
  const half = Math.ceil(REFS.length / 2);
  [REFS.slice(0, half), REFS.slice(half)].forEach((list, c) => {
    const runs = list.map((r, i) => ({ text: `[${c * half + i + 1}] ${r}`, options: { breakLine: i < list.length - 1, paraSpaceAfter: 4 } }));
    s.addText(runs, { isTextBox: true, x: M + c * 6.15, y: TOP - 0.05, w: 5.95, h: 5.6, fontSize: 11, color: TEXT, valign: "top", margin: 0 });
  });
}

// 40 Conclusion
{
  const s = dark("Conclusion and Thank You", "Conclude with three messages. The problem is real at our gate and the plate, not the tag, should decide. The approach is safe: the system advises, Allow only on an exact confident match, and everything doubtful goes to the guard. The plan is feasible: it runs on one CPU laptop with open-source tools, and its accuracy will be measured honestly. Thank the HOD, our guide and the faculty, and invite questions before the live demonstration.");
  text(s, "Conclusion", { x: M, y: 0.5, w: CW, h: 0.8, fontSize: 34, bold: true, color: WHITE, fontFace: THEME.headFontFace });
  const pts = [["Real problem", "At our gate the plate, not a movable tag, should decide who enters."], ["Safe design", "The system advises; Allow only on an exact, confident match. Doubt goes to the guard."], ["Feasible plan", "One CPU laptop, open-source tools, accuracy measured on a locked test set."]];
  pts.forEach(([h, b], i) => {
    const x = M + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w: 3.85, h: 2.4, rectRadius: 0.08, fill: { color: "24375A" }, line: { color: "24375A" } });
    text(s, h, { x: x + 0.25, y: 1.8, w: 3.4, h: 0.5, fontSize: 20, bold: true, color: "F6C453", fontFace: THEME.headFontFace });
    text(s, b, { x: x + 0.25, y: 2.4, w: 3.4, h: 1.5, fontSize: 18, color: WHITE });
  });
  text(s, "Thank You", { x: M, y: 4.55, w: CW, h: 1.1, fontSize: 48, bold: true, color: WHITE, align: "center", fontFace: THEME.headFontFace });
  text(s, "Questions and suggestions are welcome. A live demonstration follows.", { x: M, y: 5.65, w: CW, h: 0.5, fontSize: 18, color: "CBD5E1", align: "center" });
}

// ---------------------------------------------------------------- write
(async () => {
  if (count !== 42) throw new Error(`expected 42 slides, built ${count}`);
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  let md = "# Project Presentation: Slide Titles, Speaker Notes and References\n\n";
  md += "Generated by `docs/presentation/build/build_deck.js` together with `Project_Presentation.pptx`. ";
  md += "The deck has 42 slides in four PowerPoint sections (10, 11, 11 and 10 slides), one section per presenter. Slides show only page numbers.\n\n";
  md += "## Slide titles\n\n";
  let sec = "";
  for (const e of notesLog) { if (e.section !== sec) { sec = e.section; { const last = notesLog.filter((x) => x.section === sec).at(-1).n; md += `\n**Section: ${sec}** (slides ${e.n}–${last})\n\n`; } } md += `${e.n}. ${e.title}\n`; }
  md += "\n## Speaker notes\n";
  sec = "";
  for (const e of notesLog) { if (e.section !== sec) { sec = e.section; md += `\n### ${sec}\n`; } md += `\n**${e.n}. ${e.title}**\n\n${e.notes}\n`; }
  md += "\n## References\n\nNumbered as cited on the slides. Results quoted from these works are the authors' own reported results, not results of this project.\n\n";
  REFS.forEach((r, i) => { md += `${i + 1}. ${r}\n`; });
  fs.writeFileSync(NOTES_MD, md);
  console.log(`Wrote ${OUT} (${count} slides) and ${NOTES_MD}`);
})().catch((e) => { console.error(e); process.exit(1); });
