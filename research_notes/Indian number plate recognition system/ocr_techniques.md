# OCR and Character Recognition Techniques for Vehicle Number Plates (Indian Focus)

Scope: how text is read from an already-cropped plate image. Plate detection is covered by another researcher. Research done 2026-12-20.

**Source status conventions used below**
- "Verified": the page was fetched and read this session.
- "Search-snippet only": the claim came from a search-engine summary. The full text could not be fetched (403/429/binary PDF). Treat these figures as unconfirmed.
- "ID from prior knowledge": a well-known paper whose arXiv ID/URL was not re-fetched this session. The writer should spot-check these links.

---

## Q1. What is OCR, and what does its internal pipeline look like (traditional vs deep learning)?

### Takeaway
OCR turns pixels into a character string. The classical pipeline is: preprocess → find text → segment into characters → extract features → classify each character → post-process with a language model or rules. Modern deep OCR merges "segment + features + classify" into one network that reads a whole line (segmentation-free, e.g. CRNN+CTC). For plates, the "language model" is replaced by **plate syntax rules**, because plates are not dictionary words.

### Cited Findings
- Tesseract's own docs: by default it "expects a page of text when it segments an image". For small regions you must change the page segmentation mode. Its accuracy depends on binarisation, borders and resolution: "works best on images which have a DPI of at least 300 dpi". Uneven background darkness makes binarisation "suboptimal". Tesseract 5.0.0 added Adaptive Otsu and Sauvola binarisation. All of this shows the classic pipeline stages (preprocess → binarise → segment layout → recognise) — [Tesseract ImproveQuality docs](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) (verified)
- The same docs say dictionaries hurt non-dictionary text. "Disabling the dictionaries Tesseract uses should increase recognition if most of your text isn't dictionary words" (set `load_system_dawg` and `load_freq_dawg` to false). This applies directly to plates — [Tesseract ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) (verified)
- Modern scene-text OCR splits the job into a **text detector** and a **text recognizer**:
  - EasyOCR: CRAFT detector, then a CRNN recognizer ("feature extraction using ResNet and VGG, sequence labeling with LSTM, and CTC decoding") — [EasyOCR GitHub](https://github.com/JaidedAI/EasyOCR) (verified)
  - PaddleOCR PP-OCRv6: a DB-head detector, then a CTC recognizer — [PP-OCRv6 paper, arXiv 2606.13108](https://arxiv.org/html/2606.13108) (verified)

**Traditional (pre-deep-learning) character recognition: textbook background**
These are established techniques. They are described here conceptually, with no specific source fetched this session.
1. Grayscale conversion, then binarisation (global Otsu or adaptive/Sauvola).
2. **Connected-component analysis (CCA)**: each blob of connected foreground pixels is a candidate character. Blobs are filtered by height, width and aspect ratio. Alternatively, use **vertical projection profiles**, i.e. column sums of foreground pixels, where valleys mark the gaps between characters.
3. Each character blob is resized to a fixed grid, e.g. 20×20.
4. Classification, using one of:
   - **Template matching**: normalised cross-correlation against one stored template per character.
   - **Feature-based**: HOG, zoning or pixel-density features, fed to a **k-NN or SVM** classifier.
   - A small CNN.
5. Rule-based post-processing.

Weak point: everything depends on step 2. Touching characters, broken characters, bolts or screws, borders, the "IND" hologram strip, and dirt all break the segmentation. Once a character is mis-segmented, no classifier can recover it.

### Inferences
- For a student project, the classical pipeline (CCA + k-NN/SVM/CNN) is worth implementing **as a baseline**. It shows understanding of fundamentals and gives a comparison point. It should not be the final recognizer.
- The plate equivalent of an OCR "language model" is a **format grammar** (regex/finite-state syntax of Indian registration marks). This is cheap and high-value (see Q8).

### Gaps
- No single authoritative survey of classical plate OCR pipelines was fetched this session. The description above is textbook-level background.

---

## Q2. How does OCR get individual characters out of a plate? Segmentation-based vs segmentation-free; CRNN, CTC, attention and transformer recognizers

### Takeaway
There are two families:
1. **Segment-then-classify**: cut the plate into character boxes, either with CCA or with an object detector that treats each character as an object, then classify each box.
2. **Segmentation-free sequence recognition**: a CNN turns the whole plate into a left-to-right feature sequence, and a CTC or attention decoder emits the string. CRNN+CTC is the canonical design, and LPRNet and PP-OCR recognizers are variants of it.

Segmentation-free is the modern default. However, the character-detection variant of segment-then-classify handles **two-row plates** naturally, which matters for India.

### Cited Findings

**CRNN (Shi, Bai, Yao; arXiv 1507.05717; TPAMI 2017)**
- EasyOCR's recognizer is explicitly based on CRNN and cites arXiv 1507.05717, ResNet (1512.03385), LSTM and CTC — [EasyOCR GitHub](https://github.com/JaidedAI/EasyOCR) (verified)
- Paper: [arXiv 1507.05717](https://arxiv.org/abs/1507.05717)

**How CRNN works**
1. A CNN collapses image height and produces T feature columns, one per horizontal slice of the image.
2. A BiLSTM reads the columns left↔right, so each slice "sees" its neighbours.
3. A softmax gives, for each column t, a probability distribution y^t over the alphabet plus a special **blank** symbol.

**CTC (Graves et al., ICML 2006)**
- Paper: [Graves et al. 2006 (ICML)](https://www.cs.toronto.edu/~graves/icml_2006.pdf) — ID from prior knowledge
- The problem it solves: training labels are just "MH12AB1234", with no record of which column belongs to which character.
- CTC defines a collapse function B. B first merges repeated symbols, then deletes blanks. For example, "MM-H-11-2" → "MH12".
- The probability of a label sequence l sums over every frame-level path π that collapses to l:

  **p(l | x) = Σ_{π ∈ B⁻¹(l)} Π_{t=1..T} y^t_{π_t}**

- The loss is −log p(l|x). It is computed efficiently by a forward–backward dynamic program, so no per-character position labels are needed.
- Decoding options:
  - **Greedy (best-path)**: take the argmax at each column, then collapse.
  - **Beam search**: keep the top-k partial strings.
  - **Lexicon/template-constrained** beam search.
- Why the blank exists: it lets the model output genuine double letters. "AA" must appear as "A-A", because a plain "AA" would collapse to "A".

**LPRNet (Zherzdev & Gruzdev, arXiv 1806.10447)** — [ar5iv](https://ar5iv.labs.arxiv.org/html/1806.10447) (verified)
- A segmentation-free CNN trained with CTC. It "does not use Recurrent Neural Networks".
- Input is 94×24 RGB. An optional Spatial Transformer aligns the plate first.
- A wide 1×13 convolution replaces the LSTM for local context. A global context embedding is tiled and concatenated onto the feature map.
- Post-processing: beam search, then the first top-N candidate that matches a country-regulation template is returned. This improved accuracy by **0.4–0.6%**.

**Attention / transformer recognizers**
- **PARSeq** (Bautista & Atienza, ECCV 2022; arXiv 2207.06966)
  - Learns "an ensemble of internal autoregressive language models with shared weights" using permutation language modelling.
  - Reported 91.9% accuracy with synthetic training data and 96.0% with real data, on standard scene-text-recognition benchmarks (not plates).
  - Code and weights: [github.com/baudm/parseq](https://github.com/baudm/parseq)
  - Sources: [arXiv 2207.06966](https://arxiv.org/abs/2207.06966v1); [ECCV page](https://www.ecva.net/papers/eccv_2022/papers_ECCV/html/556_ECCV_2022_paper.php) (search-verified)
- **TrOCR** (Li et al., Microsoft; [arXiv 2109.10282](https://arxiv.org/abs/2109.10282), ID from prior knowledge)
  - A ViT/BEiT image encoder plus a text transformer decoder, generating text autoregressively.
  - A plate fine-tune exists: [subash1652007/indian-plate-ocr](https://huggingface.co/subash1652007/indian-plate-ocr) fine-tunes `microsoft/trocr-small-printed` (verified; see Q7).
- **SVTR** ([arXiv 2205.00159](https://arxiv.org/abs/2205.00159), ID from prior knowledge)
  - A single-visual-model recognizer from the PaddleOCR team.
  - Its light version lives on inside PP-OCRv6's "EncoderWithLightSVTR" neck — [PP-OCRv6 paper](https://arxiv.org/html/2606.13108) (verified)
- **PP-OCRv6 training trick**
  - The recognizer uses a **CTC head at inference** and an **NRTR attention head only during training**.
  - In effect, an attention decoder is used as an auxiliary teacher, while fast CTC decoding is kept for deployment — [PP-OCRv6 paper](https://arxiv.org/html/2606.13108) (verified)

**Plate-specific character-detection approach: CR-NET (Laroca et al., IET ITS 2021; arXiv 1909.01754)**
- CR-NET is "the first eleven layers of YOLO plus four additional convolutional layers". It detects and recognises all characters in the plate patch at once.
- A layout classifier predicts the plate type, and heuristics then enforce minimum and maximum character counts per layout.
- Reported results: **96.8% average end-to-end recognition rate across eight public datasets**. The authors released 38,334 labelled bounding boxes on 6,237 images.
- Sources: [arXiv 1909.01754](https://arxiv.org/abs/1909.01754v3); [published PDF](https://web.inf.ufpr.br/vri/wp-content/uploads/sites/7/2021/05/laroca2021efficient-published.pdf) (search-verified)

### Inferences
- **Segmentation-free (CRNN/CTC, LPRNet, PP-OCR rec, fast-plate-ocr)**
  - Pros: no hand-made character cutting; robust to touching or broken characters; fast.
  - Cons: assumes a **single horizontal text line**. Two-row plates must be split into rows first, or "flattened" (see Q6).
- **Character-detection (YOLO-on-characters, CR-NET)**
  - Pros: layout-agnostic, so it handles two-row plates by sorting boxes by row, then by x. It also gives per-character confidences.
  - Cons: needs bounding-box labels for every character, which is about 10× more annotation effort.
- **Attention/transformer (PARSeq, TrOCR)**
  - Pros: an implicit language model; strong on irregular text.
  - Cons: heavier, and the implicit language model can "hallucinate" plausible-looking strings. The TrOCR plate model card itself warns that "Outputs can be wrong even when they look valid."

### Gaps
- The CRNN TPAMI, CTC ICML, TrOCR and SVTR PDFs were not re-fetched. Their IDs/URLs come from prior knowledge and are widely cited, but should be spot-checked.
- No source was found that directly compares CTC and attention decoders on Indian plates.

---

## Q3. Tesseract: architecture, PSM modes, whitelists, why it struggles on plates, training

### Takeaway
Tesseract (Apache-2.0; v5 is the current major version) is a **document** OCR engine, with an LSTM line recognizer since v4. On plates it needs:
- careful cropping, binarisation and a small border;
- `--psm 7` (single line) or `--psm 8` (single word);
- dictionaries disabled;
- a whitelist (support under the LSTM engine has historically been inconsistent).

It struggles with low-resolution, skewed, unevenly lit scene images and two-row plates. Fine-tuning is possible (tesstrain) but awkward compared with Python-native trainers.

### Cited Findings

**Engine and project facts** — [tesseract-ocr GitHub](https://github.com/tesseract-ocr/tesseract) (verified)
- "Tesseract 4 adds a new neural net (LSTM) based OCR engine" that "is focused on line recognition". It "also still supports the legacy Tesseract OCR engine of Tesseract 3".
- "Major version 5 is the current stable version and started with release 5.0.0 on November 30, 2021".
- Licence: Apache-2.0. Recognises "more than 100 languages". It "can be trained".

**Page segmentation modes** — [ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) (verified)
- PSM 7: "Treat the image as a single text line".
- PSM 8: "single word".
- PSM 13: "Raw line … bypassing hacks that are Tesseract-specific".
- PSM 10: single character.

**Preprocessing rules from the official docs** — [ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) (verified)
- ≥300 DPI-equivalent resolution.
- Crop to the text area with a reasonable border (about 10 px). Large borders and dark scan edges cause spurious characters.
- For 4.x and later, use dark text on a light background.

**Whitelist (`tessedit_char_whitelist`)**
- Documented for restricting the character set, e.g. to digits only — [ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) (verified)
- GitHub issue #998 (4.00-alpha era) reported the whitelist had **no effect with LSTM-only `--oem 1`**, while it worked with the legacy engine `--oem 0` — [tesseract issue #998](https://github.com/tesseract-ocr/tesseract/issues/998) (search-snippet)
- Later forum reports are mixed. Whether it works on a given v5 build should be tested directly.

**Published plate result (search-snippet only)**
- One study notes Tesseract accuracy "can be improved significantly with a well-designed image preprocessing pipeline". It used rule-based Indian-format correction for 0/O and 8/B.
- The exact paper behind this snippet was not identified — see Q7.

### Inferences
- Why Tesseract struggles on plates:
  1. It was designed for scanned documents: clean binarisable pages at about 300 DPI.
  2. Plate crops are often 20–40 px tall, blurred, skewed, unevenly lit, and have screws, borders and an "IND" strip.
  3. Its layout analysis expects paragraphs.
  4. Its English model has a word-level language prior.
  5. Two-row plates need explicit row splitting.
- Recommended use: as a **baseline** in the comparison table, not as the production recognizer.

### Gaps
- No official page states which v5.x release fully supports whitelists in LSTM mode. This needs an empirical test.
- The tesstrain fine-tuning workflow page was not fetched this session.

---

## Q4. EasyOCR: architecture, allowlist, CPU/GPU, fine-tuning, licence

### Takeaway
EasyOCR (Apache-2.0, PyTorch) = CRAFT text detector + CRNN recognizer (ResNet/VGG features → BiLSTM → CTC). It is the easiest to integrate (`reader.readtext(img, allowlist=...)`). It runs on CPU (`gpu=False`) or GPU. It supports custom recognizer training. Development appears slow: the last listed release is 1.7.2 from September 2024. Small community benchmarks on Indian plates show **raw EasyOCR performing poorly** (22% exact match in one 190-crop test).

### Cited Findings

**Project facts** — [EasyOCR GitHub](https://github.com/JaidedAI/EasyOCR) (verified)
- Architecture: CRAFT detector (arXiv 1904.01941); CRNN recognizer with ResNet/VGG features, LSTM and CTC.
- An optional DBNet detector (`detect_network='dbnet18'`) is available.
- "80+ supported languages". Apache-2.0.
- Last release listed: "24 September 2024 – Version 1.7.2".
- CPU-only mode via `gpu=False`.
- Custom recognition training via custom_model.md; CRAFT training via trainer/craft.

**`readtext` parameters** — [EasyOCR API documentation](https://www.jaided.ai/easyocr/documentation/) (verified)

| Parameter | Default | What it does |
|---|---|---|
| `allowlist` | None | "force EasyOCR to recognize only a subset of characters" |
| `blocklist` | None | Ignored if `allowlist` is given |
| `decoder` | `'greedy'` | Also `'beamsearch'` and `'wordbeamsearch'` |
| `beamWidth` | 5 | Beams kept in beam search |
| `paragraph` | False | Merges text boxes; relevant for two-row plates |
| `contrast_ths` | 0.1 | Low-contrast boxes are processed twice |
| `adjust_contrast` | 0.5 | Target contrast for low-contrast boxes |
| `text_threshold` | 0.7 | Text confidence threshold |
| `link_threshold` | 0.4 | Link confidence threshold |
| `mag_ratio` | 1 | Image magnification |
| `min_size` | 10 | Filters boxes smaller than this (pixels) |

**Indian plate evidence (small, informal)** — [HF model card](https://huggingface.co/subash1652007/indian-plate-ocr) (verified)
- Test: 190 held-out Indian plate crops with ground-truth boxes.
- Raw EasyOCR: **22%** exact match.
- EasyOCR + format post-processing: **31%**.

### Inferences
- EasyOCR is not plate-specific: CRAFT is a general scene-text detector.
- On a two-row plate it typically returns **two separate boxes**. You must sort them by y and then x and concatenate, or use `paragraph=True`.
- On a CPU laptop, the CRAFT + CRNN pipeline is noticeably slower than a dedicated plate recognizer. Skipping CRAFT, by calling the recognizer directly on row crops, removes most of that cost.
- Slow maintenance since 2024 is a risk for Python/PyTorch version compatibility.

### Gaps
- No peer-reviewed Indian-plate benchmark with EasyOCR CPU latency figures was retrieved.

---

## Q5. PaddleOCR: latest version (as of Dec 2026), architecture, sizes, speed, licence, fine-tuning

### Takeaway
PaddleOCR's newest general OCR series is **PP-OCRv6**, released 11 June 2026 with PaddleOCR 3.7.0.
- Three tiers: tiny 1.5M, small 7.7M and medium 34.5M parameters.
- One shared LCNetV4 backbone, a DB detection head and a CTC recognition head (with an NRTR head used only in training).
- 50 languages, including English.

All accuracy and speed claims are the vendor's own in-house benchmarks. PP-OCRv5 (May 2025, PaddleOCR 3.0) is the previous generation. PaddleOCR is the engine most often reported as best "out of the box" for Indian plates in student and community projects, but this evidence is weak.

### Cited Findings

**PP-OCRv6** — [arXiv 2606.13108](https://arxiv.org/html/2606.13108) (verified)
- Architecture:
  - Backbone: LCNetV4, a MetaFormer-style design with a reparameterised 3×3 depthwise token mixer, shared by detection and recognition.
  - Detection: RepLKFPN neck + DB head.
  - Recognition: EncoderWithLightSVTR neck (medium/small) or reshape+FC (tiny), with a CTC head at inference and an NRTR head only in training.
- Model sizes:

  | Tier | Total params | Detector | Recognizer |
  |---|---|---|---|
  | Tiny | 1.5M | 0.43M | 1.1M |
  | Small | 7.7M | 2.48M | 5.2M |
  | Medium | 34.5M | 15.5M | 19M |

- In-house weighted recognition accuracy:

  | Model | Recognition accuracy |
  |---|---|
  | PP-OCRv6 medium | 83.2% |
  | PP-OCRv6 small | 81.3% |
  | PP-OCRv6 tiny | 73.5% |
  | PP-OCRv5 server | 78.1% |
  | PP-OCRv5 mobile | 73.7% |

- Detection Hmean: 86.2% / 84.1% / 80.6% (medium / small / tiny).
- End-to-end CPU latency on an Intel Xeon 8350C, in seconds per image:

  | Tier | PaddlePaddle | OpenVINO | ONNX Runtime |
  |---|---|---|---|
  | Medium | 2.05 | 1.40 | 3.31 |
  | Small | 0.79 | 0.59 | 0.61 |
  | Tiny | 0.32 | 0.20 | 0.22 |

  These figures are for full document images, not plate crops.
- Languages: 50 (tiny: 49, without Japanese).
- Release date: 11 June 2026 with PaddleOCR 3.7.0; models are on HuggingFace and ModelScope — [PaddleOCR docs v3.7.0](https://www.paddleocr.ai/v3.7.0/en/index.html); [HF PP-OCRv6 tiny rec](https://huggingface.co/PaddlePaddle/PP-OCRv6_tiny_rec) (search-verified)

**PP-OCRv5** — [PP-OCRv5 docs](http://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5.html) (verified)
- Recognition weighted average: server 0.8401, mobile 0.8015, versus PP-OCRv4 at 0.5735 / 0.5301, on the vendor's multi-scenario benchmark.
- Average latency per image (200 images):

  | Model | GPU, Tesla V100 | CPU, Xeon Gold 6271C |
  |---|---|---|
  | v5 mobile | 0.62 s | 1.75 s |
  | v5 server | 0.74 s | 4.34 s |
  | v4 mobile | — | 1.37 s |

- The page notes v5 is slower than v4 because of its larger dictionary.

**Note: two benchmark versions disagree**
- The v5 docs give a v5_server recognition figure of 0.8401.
- The v6 paper gives v5_server 78.1%.
- These are likely different benchmark versions; the figures should not be mixed.

**Other release facts**
- PaddleOCR 3.0 (PP-OCRv5) was released 20 May 2025 and claimed a "13% accuracy improvement" over the previous generation. In v3.0.1 the default models switched from mobile to server — [PaddleOCR 3.0 tech report arXiv 2507.05595](https://arxiv.org/abs/2507.05595); [v3.0.1 update notes](https://paddlepaddle.github.io/PaddleOCR/v3.0.1/en/update/update.html) (search-snippet)
- Licence: the PP-OCRv6 paper does not state a model licence. The PaddleOCR repository is generally Apache-2.0 (the writer should confirm from the repo LICENSE file).

### Inferences
- **Use only the recognizer**: for plates, skip PaddleOCR's text detector (the plate is already cropped) and run only the recognizer (e.g. PP-OCRv6 small or tiny rec) on each row crop. This cuts latency far below the full-page figures above.
- **Fine-tuning path**: PaddleOCR has the most mature fine-tuning tooling of the three general engines, with config-driven training of rec models. Fine-tuning the tiny or small rec model on a few thousand Indian row crops, with a 36-character dictionary (0–9, A–Z), is a realistic student task.
- **Ecosystem friction**: PaddlePaddle framework installation on Windows and with some CUDA versions can be harder than PyTorch. ONNX/OpenVINO export avoids this at deployment time.

### Gaps
- No independent (non-Baidu) benchmark of PP-OCRv6 on license plates was found.
- The fine-tuning docs page for 3.7 was not fetched.
- The repository licence was not re-verified this session.

---

## Q6. Plate-specific lightweight recognizers, and how each approach handles two-line (two-row) Indian plates

### Takeaway
Dedicated plate recognizers are 1–2 orders of magnitude faster than general OCR. They output a fixed-length string with no detector stage. They can be trained or fine-tuned on a few thousand Indian crops.
- **LPRNet**: 94–95% on its own private Chinese set.
- **fast-plate-ocr**: MIT licence, CCT models, sub-millisecond on GPU, ships a fine-tuning notebook.

Two-row plates are the main India-specific complication. Single-line sequence recognizers need either row splitting or a recognizer trained on whole two-row crops.

### Cited Findings

**LPRNet** — [ar5iv 1806.10447](https://ar5iv.labs.arxiv.org/html/1806.10447) (verified)
- Data: a private set of 11,696 Chinese plate crops, split 9:1.
- Accuracy and cost (Table 4):

  | Variant | Accuracy | Compute |
  |---|---|---|
  | Baseline | 94.1% | 0.71 GFLOPs |
  | Basic | 95.0% | 0.34 GFLOPs |
  | Reduced | 94.0% | 0.163 GFLOPs |

- Abstract speed claim: "3 ms/plate on GTX 1080 and 1.3 ms/plate on Intel Core i7-6700K CPU". Table 6 lists CPU (Caffe) at 11–15 ms.
- The abstract and table appear inconsistent; flag this.
- The paper does not address two-line plates.
- **Independent check**: a third-party benchmark of pretrained LPRNet on 1,000 Chinese test images measured about **90%** mean accuracy and a mean Levenshtein distance of 0.047 — [Benchmarking Algorithms for ALPR, arXiv 2203.14298](https://arxiv.org/pdf/2203.14298) (search-snippet)

**fast-plate-ocr (ankandrew)** — [GitHub](https://github.com/ankandrew/fast-plate-ocr) (verified)
- "Lightweight and fast OCR models for license plate text recognition". It expects cropped plates.
- Architecture: CCT (Compact Convolutional Transformer), S and XS sizes.
- Pretrained "global" models and speed on an RTX 3090 with ONNX Runtime, batch size 1:

  | Model | Latency | Plates per second |
  |---|---|---|
  | cct-s-v2-global-model | 0.6758 ms | ~1480 |
  | cct-xs-v2-global-model | 0.4664 ms | ~2144 |

- v2 models add an optional **region head**.
- MIT licence.
- Training on Keras 3 with TensorFlow, JAX or PyTorch backends.
- Fine-tuning notebook: `examples/tutorial_fine_tune_plate_model.ipynb`.
- Export to ONNX, TFLite and CoreML.
- The README states neither training datasets nor regions covered (accuracy is in linked JSON files). India support is **not stated**. Two-line handling is **not mentioned**.

**TrOCR fine-tuned on Indian plates (community, not peer-reviewed)** — [HF card](https://huggingface.co/subash1652007/indian-plate-ocr) (verified)
- Base model: trocr-small-printed.
- Training: about 1,500 crops from a Kaggle "Indian vehicle license plate dataset", 15 epochs.
- Results:

  | Reader | Exact match |
  |---|---|
  | Raw EasyOCR | 22% |
  | EasyOCR + format rules | 31% |
  | Fine-tuned TrOCR | 67% |

- The 67% is the best of 15 epochs selected on the same validation set, so the card calls it "optimistic"; individual epochs ranged from 44% to 67%.
- Two-line plates are listed as a "weak spot".
- Licence: dataset CC BY-NC-ND, weights non-commercial.

**Layout-aware character detection (CR-NET)**
- Handles plate layouts through character detection plus per-layout rules — [Laroca et al. 2021](https://arxiv.org/abs/1909.01754v3) (search-verified)

**Two-row handling in general engines**
- EasyOCR's `paragraph` option merges boxes — [EasyOCR docs](https://www.jaided.ai/easyocr/documentation/) (verified)
- One community ANPR project reportedly uses EasyOCR as a fallback that "joins the two rows of two-line plates" (search-snippet; repo not verified).

### Inferences
Ways to handle Indian two-row plates (two-wheelers, autos, many commercial vehicles):

| Option | How it works | Trade-off |
|---|---|---|
| (a) Row split + 1-line recognizer | Detect rows with CRAFT/DB/PP-OCR det boxes, or with a horizontal projection profile valley; sort top-to-bottom; recognise each row; concatenate | Simple; reuses any OCR; fails if the row split is wrong |
| (b) "Stitch" rows side by side | Cut the plate at the row boundary and place the bottom row to the right of the top row, giving one long line | Lets single-line CTC models read it; a common trick in Chinese/Brazilian two-row work (no source verified this session) |
| (c) Train on whole two-row crops | A fixed-slot recognizer, e.g. fast-plate-ocr-style max-length slots or attention decoders, learns a reading order across rows | Needs enough two-row training samples |
| (d) Character detection | Run YOLO on characters; cluster boxes into rows by y-centre; sort each row by x | Most layout-robust; needs per-character box labels |

- Recommendation: (a) for a pretrained baseline, then (c) or (d) as the "custom" contribution. Report accuracy **separately for one-row and two-row plates**. This is an India-specific evaluation slice few published studies report.

### Gaps
- No peer-reviewed paper with a public Indian two-row plate OCR benchmark was found in this session's searches.
- fast-plate-ocr's training data and regions were not determined.
- Whether fast-plate-ocr's global models read Indian plates well without fine-tuning is unknown. This needs testing.

---

## Q7. Published comparisons: Tesseract vs EasyOCR vs PaddleOCR on license plates (especially Indian)

### Takeaway
Published head-to-head comparisons on Indian plates are mostly **small, single-dataset studies in conference proceedings or lower-tier journals**. Their figures conflict:
- PaddleOCR usually ranks first.
- EasyOCR and Tesseract swap places depending on the study.

No large, public, peer-reviewed Indian benchmark comparing all three was found. Community tests with exact-match metrics show **much lower** absolute accuracy for raw pretrained engines than the 90%+ figures typical in student papers.

### Cited Findings

**Peer-reviewed/proceedings, search-snippet only (full text not accessed)**
- **Reddy, Shruthi et al.**, "License Plate Detection using YOLO v8 and Performance Evaluation of EasyOCR, PaddleOCR and Tesseract"
  - Search summaries attribute to an Indian-plate study (fine-tuned YOLOv8n) a PaddleOCR OCR accuracy of **99%**, with PaddleOCR "consistently outperform[ing]" the others.
  - Dataset size and metric definition were not verified.
  - [Semantic Scholar](https://www.semanticscholar.org/paper/License-Plate-Detection-using-YOLO-v8-and-of-and-Reddy-Shruthi/a059d87e2454b962995aef2a12f558a1963fb1cd); the fetch returned 403/429.
- **Vedhaviyassh et al.**, "Comparative Analysis of EasyOCR and TesseractOCR for Automatic License Plate Recognition using Deep Learning Algorithm"
  - Search summaries report EasyOCR **>95%** versus Tesseract **90%**. These figures are not verified against the full text.
  - [Semantic Scholar](https://www.semanticscholar.org/paper/Comparative-Analysis-of-EasyOCR-and-TesseractOCR-D.R.Vedhaviyassh-M.Safa/f98e59aa26d6df85926febde9cf81eef5b6edf48); [ResearchGate](https://www.researchgate.net/publication/367196316_Comparative_Analysis_of_EasyOCR_and_TesseractOCR_for_Automatic_License_Plate_Recognition_using_Deep_Learning_Algorithm)
- **"Real-Time Car License Plate Recognition System: A Comparative Study"**
  - Snippet reports EasyOCR **70%** versus Tesseract **68%** on static images.
  - [ResearchGate](https://www.researchgate.net/publication/386163765_Real-Time_Car_License_Plate_Recognition_System_A_Comparative_Study)
- **A 2026 comparison in the Journal of Applied Informatics and Computing (JAIC)**, Vol. 10 No. 4, Aug 2026
  - Appears to be Indonesian; the PDF could not be text-extracted this session.
  - [PDF](https://jurnal.polibatam.ac.id/index.php/JAIC/article/download/13437/3872/44369)
- **Multilingual OCR study, ICON 2024 (not plate-specific)**
  - EasyOCR performs lowest across most languages, particularly Hindi and Arabic.
  - [ACL Anthology](https://aclanthology.org/2024.icon-1.48.pdf) (search-snippet)

**Community benchmarks with stricter exact-match metrics**
- [HF indian-plate-ocr](https://huggingface.co/subash1652007/indian-plate-ocr) (verified):
  - Setup: 190 Indian crops.
  - Results: EasyOCR raw 22%; with format rules 31%; fine-tuned TrOCR 67%.
- Other GitHub projects, **not verified; repo attribution uncertain**:
  - One reports a plate-specific ONNX model at **62.3%** exact match, versus EasyOCR **10.7%** and **25.7%** with format rules. The snippet may come from [aaradhya233/license-plate-reader](https://github.com/aaradhya233/license-plate-reader).
  - Another reports **44.19%** end-to-end with baseline PaddleOCR. The same author says a custom CRNN-BiLSTM overfit on limited data.
  - Candidate repos: [prachikale05/Automatic_Number_Plate_Recognition](https://github.com/prachikale05/Automatic_Number_Plate_Recognition), [svasanth2508/PlateScope](https://github.com/svasanth2508/PlateScope), [Likith-2004/platevision-anpr](https://github.com/Likith-2004/platevision-anpr).
- Student-journal papers:
  - A YOLOv11 + PaddleOCR paper reports 97% OCR character accuracy — [IJCT 2025](https://ijctjournal.org/wp-content/uploads/2025/06/Automatic-Number-Plate-Recognition-using-YOLOv11.pdf) (search-snippet)
  - An IJARSCT paper reports about 90% — [IJARSCT](https://www.ijarsct.co.in/Paper27755.pdf) (search-snippet)
  - Neither has a public dataset or a two-line breakdown.

### Inferences
- **Why the published numbers vary so widely:**
  1. Metric differences: per-character accuracy versus whole-plate exact match.
  2. Tiny, clean test sets, often a few dozen to a few hundred daytime car images.
  3. No standard Indian test split.
  4. Post-processing included or not.
  5. One-row-only test sets.
- A 95% character accuracy can coexist with roughly 60–70% plate exact match: with 10 characters at 0.95 each, if errors were independent, 0.95¹⁰ ≈ 0.60. (This is arithmetic, not a sourced figure.)
- **Opportunity for the team**: a reproducible benchmark of Tesseract / EasyOCR / PaddleOCR (v5/v6 rec) / fast-plate-ocr / a fine-tuned model on **one fixed Indian test split**, reporting:
  - character accuracy, plate exact match, and normalised edit distance;
  - CPU latency;
  - one-row versus two-row results;
  - day versus night results.

  That is a genuine, defensible academic contribution.

### Gaps
- Full texts of the Indian comparison papers could not be retrieved (403/429). Their dataset sizes, metrics and venues are **unverified**, and their figures should be cited cautiously or re-checked by the writer.
- No large peer-reviewed Indian benchmark of all three engines exists in the sources found.

---

## Q8. Is pretrained OCR enough for Indian plates? Common confusions and how to reduce wrong predictions

### Takeaway
Raw pretrained general OCR is **not sufficient** for reliable whole-plate reads on Indian data. The available evidence:
- 22% exact match for EasyOCR.
- About 44% end-to-end for baseline PaddleOCR (unverified).
- About 31% even with format rules.

Fine-tuning on a few thousand Indian crops more than doubles exact match in community tests (22% → 67% for a fine-tuned TrOCR on about 1,500 crops). That figure is optimistic and comes from a small validation set.

The cheapest large gains come from:
1. **constraining the alphabet** (A–Z, 0–9);
2. **position-aware letter/digit correction using Indian plate syntax**;
3. **template-constrained decoding** (rank top-N beam candidates by grammar validity);
4. **multi-frame voting** on video;
5. **confidence thresholds** that send uncertain reads to "manual review" rather than to the database.

### Cited Findings

**Fine-tuning gain**
- EasyOCR raw 22% → fine-tuned TrOCR 67% exact match (best epoch; range 44–67%) on 190 Indian crops — [HF card](https://huggingface.co/subash1652007/indian-plate-ocr) (verified)

**Template-constrained decoding**
- LPRNet returns the first top-N beam-search candidate that matches country-regulation templates, giving **+0.4–0.6%** accuracy — [LPRNet](https://ar5iv.labs.arxiv.org/html/1806.10447) (verified)
- CR-NET pipelines apply per-layout character-count heuristics — [Laroca 2021](https://arxiv.org/abs/1909.01754v3) (search-verified)

**Multi-frame (temporal) voting**
- Laroca et al. (IJCNN 2018; arXiv 1802.09567) recognise each frame independently, then combine results per vehicle by majority vote.
- On SSIG, whole-plate accuracy was **85.45% single-frame → 93.53% with temporal redundancy**, with character recognition at 97.83%. These figures come from the authors' slides.
- Sources: [arXiv 1802.09567](https://arxiv.org/abs/1802.09567v2); [author slides](https://www.inf.ufpr.br/lazjunior/presentations/laroca2018robust.pdf) (search-snippet)

**Alphabet restriction**
- EasyOCR `allowlist` — [docs](https://www.jaided.ai/easyocr/documentation/) (verified)
- Tesseract `tessedit_char_whitelist`; LSTM support is historically unreliable — [ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html); [issue #998](https://github.com/tesseract-ocr/tesseract/issues/998)
- PaddleOCR: a custom character dictionary when fine-tuning (inference; the docs page was not fetched).

**Rule-based correction for Indian plates**
- A study used rule-based correction for Indian formats to fix 0/O and 8/B confusions (search-snippet; paper not identified).

**Indian BH-series format: official source**
- MoRTH notification GSR 594(E), 26 Aug 2021, effective 15 Sep 2021, defines the registration mark format **"YY BH #### XX"**:
  - YY = year of first registration;
  - #### = random 0000–9999;
  - XX = letters AA–ZZ;
  - black text on a white background.
- Secondary sites claim I and O are excluded from the XX letters. The notification itself does not say so, as summarised.
- Source: [PIB release](https://pib.gov.in/PressReleasePage.aspx?PRID=1749764) (search-verified)

### Inferences

**Common confusions and position-aware correction**
- Standard format (ID from prior knowledge, not sourced this session; confirm with the standards researcher): `SS DD L{1,3} NNNN`, e.g. MH 12 AB 1234, plus the BH format `YY BH NNNN LL`.
- Each slot is therefore *known* to be a letter or a digit.
- Correction map applied by slot:

| In a **digit** slot, map | In a **letter** slot, map |
|---|---|
| O, D, Q → 0 | 0 → O (or D/Q by context) |
| I, L → 1 | 1 → I |
| Z → 2 | 2 → Z |
| S → 5 | 5 → S |
| G → 6 | 6 → G |
| B → 8 | 8 → B |
| T → 7 (rare) | 7 → T (rare) |

- First two characters: validate against the list of state/UT codes (MH, DL, KA, TN, …), plus BH.

**Better than hard character swapping: format-constrained decoding**
1. Keep the recognizer's top-k beam candidates, or its per-position probability matrix.
2. Choose the highest-probability string that matches the grammar.

This uses the model's own uncertainty rather than blind substitution.

**Confidence-based routing**
- For CTC models, the plate confidence = product (or minimum) of per-character max probabilities.
- Below a threshold, store the record as "unverified" with the image for human review. Do not auto-register it.

**Ensembles**
- Run two recognizers, e.g. fine-tuned PaddleOCR rec and fast-plate-ocr.
- If both agree and the result is grammar-valid → accept.
- If they disagree → pick the more confident valid read, or flag for review.
- This adds cost, so it is better done on CPU only for the final frame.

**Multi-frame fusion for video**
- Track each vehicle across frames (tracking IDs from the detection side).
- Per character position, take a confidence-weighted vote across frames. Alternatively, vote over whole valid strings.

**Preprocessing that matters for recognizers**
- Upscale small crops; CLAHE contrast; deskew/rectify (perspective warp using plate corners).
- Make sure the polarity matches what the engine expects (dark text on light background for Tesseract 4+).
- Heavy binarisation usually *hurts* deep recognizers trained on RGB or greyscale. Do not apply Tesseract-style binarisation to CRNN or PaddleOCR inputs (inference from how these models are trained; not directly sourced).

### Gaps
- No peer-reviewed study was found quantifying the gain from Indian position-aware correction specifically.
- The rule list above is a design recommendation. Its effect should be measured by the team as an ablation (with vs without rules).
- The standard (non-BH) Indian registration format should be cited from CMVR/MoRTH by the standards researcher.

---

## Q9. Summary comparison and recommendation for a 5-member B.Tech team

### Takeaway
Use pretrained engines (Tesseract, EasyOCR, PaddleOCR rec) as **baselines**. Then **fine-tune a lightweight plate recognizer** — PaddleOCR PP-OCRv6 tiny/small rec, or fast-plate-ocr CCT — on Indian crops including two-row plates. Wrap it with:
- an Indian-syntax constrained decoder;
- confidence-based review routing;
- multi-frame voting.

The contribution is the **benchmark + Indian-specific post-processing + two-row handling + ablations**. Swapping one OCR library for another is not a contribution.

### Cited Findings (basis for the table)
- Tesseract — [GitHub](https://github.com/tesseract-ocr/tesseract), [ImproveQuality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
- EasyOCR — [GitHub](https://github.com/JaidedAI/EasyOCR), [docs](https://www.jaided.ai/easyocr/documentation/)
- PP-OCRv6 — [arXiv 2606.13108](https://arxiv.org/html/2606.13108)
- fast-plate-ocr — [GitHub](https://github.com/ankandrew/fast-plate-ocr)
- LPRNet — [ar5iv](https://ar5iv.labs.arxiv.org/html/1806.10447)
- Indian community numbers — [HF card](https://huggingface.co/subash1652007/indian-plate-ocr)

| Engine | Recognizer type | Licence | Plate-specific? | CPU feasible? | Two-row support | Fine-tuning ease | Indian-plate evidence |
|---|---|---|---|---|---|---|---|
| Tesseract 5 | LSTM line OCR (+ legacy) | Apache-2.0 | No (document OCR) | Yes | Manual row split | Hard (tesstrain) | Weak; preprocessing-dependent |
| EasyOCR 1.7.2 | CRAFT + CRNN (ResNet/VGG-BiLSTM-CTC) | Apache-2.0 | No | Yes (slow with CRAFT) | Separate boxes / `paragraph` | Moderate (PyTorch trainer) | 22% raw, 31% with rules (190 crops, informal) |
| PaddleOCR PP-OCRv6 | LCNetV4 + LightSVTR + CTC (NRTR aux) | Repo Apache-2.0 (confirm) | No | Yes (tiny/small) | Det boxes per row | Good (config-driven) | Often best in student papers; no rigorous Indian benchmark |
| LPRNet | CNN + CTC, no RNN | Paper (various re-implementations) | Yes | Yes | Not addressed | Must train from scratch | 94–95% on private Chinese set; ~90% independent |
| fast-plate-ocr | CCT transformer, fixed slots | MIT | Yes | Yes (ONNX) | Not documented | Good (notebook) | None found for India |
| TrOCR fine-tune | ViT encoder + text decoder | MIT base; community weights non-commercial | Via fine-tune | Slow-ish | Weak spot | Moderate (HF) | 67% exact match (optimistic) |
| Character-detector (YOLO / CR-NET) | Per-character detection | Depends | Yes | GPU preferred | Natural (cluster by row) | Needs char boxes | 96.8% average across 8 non-Indian datasets |

### Inferences
- **Pretrained vs fine-tuned: answer.** Pretrained OCR is adequate for a demo on clean, single-row car plates. It is *not* adequate for a defensible evaluation on real Indian traffic data (two-wheelers, two-row plates, non-standard fonts, dirt, night IR). Plan for fine-tuning from day one. Collect and label 2,000–5,000 Indian crops, oversampling two-row and difficult plates.
- **Metrics to report**:
  - character accuracy;
  - plate-level exact match;
  - normalised edit distance (1 − Levenshtein / length);
  - per-slot confusion matrix (which shows the O/0, B/8 problems);
  - CPU ms per plate;
  - all of the above sliced by one-row vs two-row and day vs night.
- **Suggested ablations**:
  1. raw OCR;
  2. + allowlist;
  3. + position rules;
  4. + constrained beam decoding;
  5. + multi-frame voting.

  Each step's gain becomes a results table.
- **Overengineering to avoid**: training a transformer OCR from scratch; custom CTC implementations. Use library trainers.

### Gaps
- Real CPU latency of PP-OCRv6 rec-only and fast-plate-ocr on a typical student laptop for a single plate crop was not found. The team should measure it.
- The PaddleOCR licence and fast-plate-ocr training data were not confirmed this session.
