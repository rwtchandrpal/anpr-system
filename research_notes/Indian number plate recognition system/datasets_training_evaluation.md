# Datasets, Training Methodology and Evaluation for an Indian ANPR System

> Scope: public license-plate (LP) datasets (Indian first), how to prepare data and fine-tune detection and OCR models, and how to evaluate an ANPR pipeline rigorously. Researched December 2026. Every cited claim has an inline source. Items I could not verify are listed under "Gaps". Text under "Inferences" is my own reasoning or recommendation, not an established fact.

---

## Q1. Which Indian license plate datasets actually exist, and are they usable?

### Takeaway
No large, freely downloadable, academically standard Indian end-to-end ALPR benchmark exists in the way CCPD (China) or RodoSol-ALPR (Brazil) do. The largest academic Indian dataset (Indian Licence Plate Dataset in the wild, 16,192 images) is **not publicly released**. The usable Indian options are mid-sized, detection-only, or community datasets with weak documentation (Mendeley NPDS, Kaggle, Roboflow Universe). A recent dataset with OCR text labels (VisionPlate_ANPR) sits behind an IEEE DataPort subscription. This gap is itself a project opportunity.

### Cited Findings

**1. Indian Licence Plate Dataset in the wild (Tanwar, Tiwari, Chowdhry, arXiv 2111.06054, 2021)**
- 16,192 images with 21,683 plates. Each plate is annotated with 4 corner points, and the characters are annotated too. — [arXiv 2111.06054](https://arxiv.org/abs/2111.06054)
- Motivation: models trained on large Chinese and Brazilian datasets do not transfer well to Indian plates because font styles and plate designs differ. — [arXiv 2111.06054](https://arxiv.org/abs/2111.06054)
- Baselines: two-stage pipeline (plate localisation, then LPRNet-based OCR on the crop). FCOS detection AP = 0.8310 and HRNet segmentation AP = 0.8313 at IoU 0.5. Character accuracy was 75.6 with 4-point cropping (rectification) and 66.3 with 2-point (axis-aligned) cropping. FPS was measured on an RTX 2070 at 1920×1080 (12 FPS for FCOS, 14 FPS for HRNet). — [GitHub sanchit2843/Indian_LPR](https://github.com/sanchit2843/Indian_LPR)
- **Availability:** the authors say they "can't make dataset public" and are still reviewing the legal side of releasing Indian road data, with no release date. They point users to Kaggle "Indian License Plates with Labels" and to IIIT's IDD as alternatives. — [GitHub sanchit2843/Indian_LPR](https://github.com/sanchit2843/Indian_LPR)

**2. Indian Number Plate Dataset (IURS) / NPDS — Mendeley Data**
- 19,309 images, COCO-format annotations made with the Roboflow tool, licensed CC BY 4.0. Authors are from Kadi Sarva Vishwavidyalaya, Gujarat. Version 1 published 15 Sep 2026, DOI 10.17632/sxrnr7hwtk.1. — [Mendeley Data](https://data.mendeley.com/datasets/sxrnr7hwtk/1)
- Images were resized to 640×640 and **augmented, with each source image producing three augmented versions**. The page does not mention transcribed plate-text labels, so treat it as detection-only. — [Mendeley Data](https://data.mendeley.com/datasets/sxrnr7hwtk/1)
- The same group has a related character-level dataset, "Indian Number Plate Character Dataset (IURS) – ANPRINR". — [Mendeley Data znghtgfnnf](https://data.mendeley.com/datasets/znghtgfnnf/1) (contents not verified)

**3. VisionPlate_ANPR (IEEE DataPort, Amrita Vishwa Vidyapeetham)**
- Contains Indian vehicle classification data, LP detection data in YOLOv8 format (classes "Vehicle" and "License Plate"), and an OCR dataset of cropped plates "with corresponding ground truth text sequences". It covers Indian commercial vehicles, including hand-painted, non-standard fonts. Licensed CC BY 4.0, but **access requires an IEEE DataPort subscription**. Created 13 Oct 2026, updated 2 Nov 2026. Download sizes are 3.85 GB (detection) and 2.72 GB (OCR). The image count is not stated. — [IEEE DataPort](https://ieee-dataport.org/documents/visionplateanpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset)
- IEEE DataPort lists other Indian plate entries (for example "indian license plate recognition dataset yolo ocr"). — [IEEE DataPort keyword page](https://ieee-dataport.org/keywords/indian-license-plates), [entry](https://ieee-dataport.org/documents/indian-license-plate-recognition-dataset-yolo-ocr) (not individually verified)

**4. Kaggle "Indian License Plates with Labels" (kedarsai)**
- The page exists and is the alternative the Indian_LPR authors recommend. — [Kaggle](https://www.kaggle.com/datasets/kedarsai/indian-license-plates-with-labels); [Indian_LPR README](https://github.com/sanchit2843/Indian_LPR)
- The page did not render its metadata, so the image count, license and label type could not be verified. A reseller page describes a Kaggle-origin Indian set that "initially consisted of 181 images" annotated with makesense.ai. A separate Kaggle file, `Indian_Number_plates.json`, has "content, annotation and extras" columns. — [gts.ai page](https://gts.ai/dataset-download/indian-license-plates-with-labels/) (secondary/reseller source; treat with caution)

**5. DataCluster Labs "Indian Number Plates" (Roboflow Universe / Hugging Face)**
- The Hugging Face copy is a free sample subset "for evaluation purposes only". The full dataset is commercially licensed. — [Hugging Face Dataclusterlabspvtltd](https://huggingface.co/datasets/Dataclusterlabspvtltd/indian-number-plates-dataset)
- The Roboflow Universe page exists, but WebFetch returned HTTP 403, so its size and license were not verified. — [Roboflow Universe](https://universe.roboflow.com/datacluster-labs-agryi/indian-number-plates-9oobq)

**6. IDD (India Driving Dataset, IIIT Hyderabad / INAI)**
- IDD has 10,000 images finely annotated with 34 classes, from 182 drive sequences on Indian roads in Hyderabad and Bengaluru. It is a **semantic-segmentation driving-scene dataset, not an LP dataset**. — [IDD WACV'19 paper](https://cseweb.ucsd.edu/%7Emkchandraker/pdf/wacv19_idd.pdf); [INAI IDD page](https://inai.iiit.ac.in/domains/idd.html)
- The Indian_LPR authors say IDD images "would need plate annotation". — [Indian_LPR README](https://github.com/sanchit2843/Indian_LPR)
- The sibling dataset IDD-3D **blurs all faces and license plates**, first automatically and then with manual quality inspection. — [IDD-3D arXiv 2210.12878](https://arxiv.org/pdf/2210.12878)

**7. Indian commercial truck plates (Agrawal & Joshi, arXiv 2211.13194, 2022)**
- Introduces a dataset of Indian commercial truck plates for weighbridge automation. Uses YOLOv7 for detection and PARSeq for recognition, and reports 95.82% accuracy on their dataset (the abstract does not say whether this is character-level or plate-level). It is an arXiv preprint with no stated peer-reviewed venue. — [arXiv 2211.13194](https://arxiv.org/abs/2211.13194)
- The search excerpts say the model was pretrained on synthetic and public text data and then fine-tuned on 2,237 real plate images, with 239 for validation. The synthetic plates used a yellow background and text in one of 8,445 fonts, generated for different states and district codes so that rare or missing state/district codes were represented. — search-result excerpts of [arXiv 2211.13194 PDF](https://arxiv.org/pdf/2211.13194) (not re-read in full)

### Inferences
- **Recommended Indian data strategy (recommendation):** (a) Use Mendeley NPDS (CC BY 4.0) and/or Roboflow/HF Indian sets for **detector** training. (b) Build a **small, carefully labelled Indian OCR set** yourselves (crop + text) because public, freely downloadable Indian text-labelled data is scarce. (c) Supplement it with synthetic Indian plates. (d) Keep a self-collected, never-seen test set.
- **NPDS leakage risk:** NPDS ships augmented copies (three per source image). If you randomly split it into train and test, augmented siblings of the same original can land on both sides and inflate scores. Wherever possible, de-augment the data or group by source image before splitting.
- Because the largest academic Indian set is unreleased, its baseline numbers (AP ≈ 0.83, character accuracy 75.6) cannot be directly reproduced. They are useful only as a rough reference point.

### Gaps
- Exact size, license and label type of Kaggle "Indian License Plates with Labels" and of the DataCluster/Roboflow Indian sets (pages did not render or returned 403).
- Image count and real-world openness of VisionPlate_ANPR (subscription-gated).
- Whether the original IDD release blurs plates (only IDD-3D's blurring is confirmed).
- I found no verified Indian **video-track** LP dataset (Indian counterpart to UFPR-ALPR).

---

## Q2. Which international datasets matter, and what are their characteristics?

### Takeaway
The best-documented, most-cited public ALPR datasets are Brazilian (UFPR-ALPR, RodoSol-ALPR, SSIG-SegPlate), Chinese (CCPD) and Taiwanese (AOLP). Most require a license agreement or password for academic, non-commercial use. They are valuable for **pretraining and cross-dataset experiments**, but their fonts and layouts differ from Indian plates.

### Cited Findings

**Catalogue table (all figures from the cited sources)**

| Dataset | Region | Size | Annotations / setting | Access / license | Source |
|---|---|---|---|---|---|
| CCPD (ECCV 2018) | Mainland China (Hefei parking) | Paper: >250k unique car images; current version 366,789 images (later versions add CCPD-Green, 8-character green NEV plates) | One plate per image, 7-character plates; annotations (bbox, 4 corners, plate text, tilt/blur/brightness) **encoded in file names** | MIT license | [ECCV paper](https://openaccess.thecvf.com/content_ECCV_2018/papers/Zhenbo_Xu_Towards_End-to-End_License_ECCV_2018_paper.pdf), [GitHub detectRecog/CCPD](https://github.com/detectRecog/CCPD), [Laroca 2023 (size note)](https://arxiv.org/pdf/2304.04653) |
| UFPR-ALPR (2018) | Brazil | 4,500 images (>30,000 characters) from 150 vehicles, 30 frames per vehicle, 1920×1080, captured **from a moving vehicle with a moving camera** | Video-track structure; 40/40/20 train/test/val split | Academic, non-commercial; license agreement required | [UFPR page](https://web.inf.ufpr.br/vri/?p=1562), [GitHub](https://www.github.com/raysonlaroca/ufpr-alpr-dataset), [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567) |
| RodoSol-ALPR (2022) | Brazil (Espírito Santo toll booths) | 20,000 images at 1280×720: 5k cars/Brazilian plates, 5k motorcycles/Brazilian, 5k cars/Mercosur, 5k motorcycles/Mercosur | Static cameras; day/night, clear/rain; faces blurred; split 8,000 train / 4,000 val / 8,000 test | Public to the research community through GitHub (agreement process) | [Laroca et al. 2022](https://ar5iv.labs.arxiv.org/html/2201.00267), [PapersWithCode](https://paperswithcode.com/dataset/rodosol-alpr) |
| SSIG-SegPlate (2016) | Brazil | 2,000 images, 1920×1080 | Static camera; frames grouped per vehicle | Academic | [Laroca et al. 2022 table](https://ar5iv.labs.arxiv.org/html/2201.00267) |
| AOLP (2013) | Taiwan | 2,049 images: AC 681 (access control), LE 757 (law enforcement), RP 611 (road patrol, mobile camera) | No standard split; common protocol trains on two subsets and tests on the third | Password on request with affiliation details | [GitHub AvLab-CV/AOLP](https://github.com/AvLab-CV/AOLP), [Laroca 2022 table](https://ar5iv.labs.arxiv.org/html/2201.00267) |
| Caltech Cars (1999) | California, USA | 126 images, 896×592 | — | — | [Laroca 2022 table](https://ar5iv.labs.arxiv.org/html/2201.00267) |
| EnglishLP (2003) | Europe | 509 images, 640×480 | — | — | same |
| UCSD-Stills (2005) | California, USA | 291 images, 640×480 | — | — | same |
| ChineseLP (2012) | Mainland China | 411 images | — | — | same |
| OpenALPR-EU (2016) | Europe | 108 images | — | — | same |
| UFPR-SR-Plates | Brazil | 10,000 LP **tracks**, 10 consecutive images each | For super-resolution / multi-frame LPR | — | [arXiv 2505.06393](https://arxiv.org/pdf/2505.06393v1.pdf) |
| HF keremberke/license-plate-object-detection | Mixed (Roboflow "Vehicle Registration Plates", Augmented Startups) | 8,823 images (6,176 train / 1,765 val / 882 test) | COCO bboxes, single class `license_plate`; **no text labels** | CC BY 4.0 | [Hugging Face](https://huggingface.co/datasets/keremberke/license-plate-object-detection) |
| Open Images V7 — "Vehicle registration plate" class | Global (Flickr) | V7 detection subset has 601 classes, 1,743,042 training images in total; per-class plate count not verified | Bounding boxes only | Open Images license (CC BY 2.0 annotations; image licenses vary) | [Ultralytics Open Images V7](https://docs.ultralytics.com/datasets/detect/open-images-v7) |

- RodoSol-ALPR difficulty: **no tested model (including two commercial systems) exceeded 70% recognition** on its test set in the cross-dataset study. — [Laroca et al. 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)
- RodoSol-ALPR has 10,000 motorcycle images, the largest count among public ALPR datasets according to its authors. This matters for India because two-line motorcycle plates are common. — [Laroca et al. 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)
- CCPD's size has been reported inconsistently ("250K", "280–290K", current 366,789), so cite the exact version you download. — [Laroca et al. 2023](https://arxiv.org/pdf/2304.04653)
- A derivative, RodoSol-LR-HR, is released for academic research only via a signed license agreement sent to the authors. — search excerpt of [lpr-rsr GitHub](https://www.github.com/valfride/lpr-rsr)

### Inferences
- For an Indian project, the most useful international sets are **CCPD** (MIT license, huge, but single-line Chinese layout with Chinese-character province prefix), **RodoSol-ALPR** (motorcycles, two-line plates, day/night), and **UFPR-ALPR** (video tracks, ideal for multi-frame voting experiments). Use them mainly for **detector pretraining** and **cross-dataset generalisation** experiments, not as the main OCR training source.
- License agreements (UFPR, RodoSol, AOLP) usually require a faculty supervisor's signature. Start requests early, in week 1.

### Gaps
- Exact per-class box count for "Vehicle registration plate" in Open Images V7 (the only figure found was for V4, with unlabeled columns: 7852/512/1570 — [LearnOpenCV](https://learnopencv.com/fast-image-downloader-for-open-images-v4/)).
- CD-HARD, PKU and CLPD were not individually verified in this session.
- The exact current access procedure for RodoSol-ALPR (GitHub states it is public to researchers; one excerpt suggests an agreement step).

---

## Q3. How should we prepare and annotate a custom dataset?

### Takeaway
Use a maintained tool (CVAT, Label Studio or Roboflow). LabelImg is archived. Annotate the plate detector boxes and plate **text strings** as separate deliverables, under written annotation guidelines.

### Cited Findings
- LabelImg's repository is **archived**, and its notice says it "is now part of the Label Studio community". It still installs via pip, but its maintenance status is a concern for an ongoing project. — [ecosyste.ms record](https://awesome.ecosyste.ms/projects/github.com%2Fheartexlabs%2FlabelImg); [Roboflow LabelImg integration](https://roboflow.com/integration/labelimg); [Roboflow blog](https://roboflow.com/blog/labelimg)
- Mendeley NPDS was annotated with Roboflow's tool and exported to COCO. — [Mendeley Data](https://data.mendeley.com/datasets/sxrnr7hwtk/1)
- The Indian_LPR authors annotated **4 corner points** per plate rather than 2-point boxes. 4-point crops (which allow perspective rectification) improved character accuracy from 66.3 to 75.6. — [Indian_LPR README](https://github.com/sanchit2843/Indian_LPR)
- **PaddleOCR recognition label format:** a `rec_gt_train.txt` file in which each line is `image_path<TAB>label`. The separator must be a tab, and other separators cause training errors. You also need a UTF-8 character dictionary file with one character per line, referenced via `character_dict_path`. — [PaddleOCR recognition docs](https://paddlepaddle.github.io/PaddleOCR/main/en/ppocr/model_train/recognition.html)
- **fast-plate-ocr** training takes a model config, a plate config and a labelled CSV of train/val annotations. It includes a dataset pre-validation step that checks for missing images and invalid characters. — [fast-plate-ocr docs](https://ankandrew.github.io/fast-plate-ocr/1.0/training/cli/train); [GitHub](https://github.com/ankandrew/fast-plate-ocr)
- **Ultralytics YOLO** detection labels: one `.txt` per image with normalised boxes, plus a `data.yaml`. VisionPlate_ANPR is distributed in this format. — [IEEE DataPort VisionPlate](https://ieee-dataport.org/documents/visionplateanpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset)

### Inferences (recommended annotation guidelines)
- **Box:** a tight box around the plate's outer border (including the border, excluding the bumper or frame). If possible, also annotate the 4 corners (CVAT polygon/keypoints) so that rectification can be studied as an ablation.
- **Text label:** store uppercase, no spaces, no hyphens, e.g. `MH12AB1234`. Store line structure separately (`one_line` / `two_line`) and attributes: vehicle type, plate type (white / yellow commercial / green EV / HSRP / non-standard / hand-painted), and condition flags (night, blur, angle > 30°, partial occlusion, dirty). These attributes enable **condition-stratified evaluation** later.
- Mark unreadable characters with a reserved symbol (e.g. `?`) and exclude or separately report those samples rather than guessing.
- Have two members label a 5–10% overlap subset and measure agreement (exact-match on text) to estimate label noise.
- **Tool choice:** CVAT or Label Studio (self-hosted, free) for corners and attributes. Roboflow is the fastest for boxes plus YOLO export, but check its free-tier public-data terms before uploading campus images.

### Gaps
- I did not fetch CVAT or Label Studio docs in this session, so the specific feature claims above (polygons/keypoints, attributes) are general knowledge, not verified here.
- I did not verify Roboflow free-tier data visibility terms.

---

## Q4. How should we split data to avoid leakage (near-duplicates, same vehicle, same track)?

### Takeaway
Random image-level splits are unsafe for ALPR. The same plate or vehicle appearing in both train and test is common and inflates reported accuracy. Split by **vehicle/plate ID or track**, and ideally also hold out a **location/day/camera**.

### Cited Findings
- Laroca et al., "Do We Train on Test Data? The Impact of Near-Duplicates on License Plate Recognition" (IJCNN 2023) found **many near-duplicates** (different images of the same LP) across the training and test sets of **AOLP and CCPD**, the two most popular LPR datasets. — [arXiv 2304.04653](https://arxiv.org/abs/2304.04653v1)
- Re-training six OCR models on duplicate-free ("fair") splits produced a substantial decrease in recognition rates, and on one dataset the **ranking of models changed considerably**. The authors conclude that duplicates have "significantly biased" evaluation and development, and that such setups risk comparing models on their capacity to memorise. — [arXiv 2304.04653](https://arxiv.org/abs/2304.04653v1); [project page](https://raysonlaroca.github.io/supp/lpr-train-on-test)
- Fair splits and the list of duplicates are released on the project page (splits.zip, duplicates.zip). — [project page](https://raysonlaroca.github.io/supp/lpr-train-on-test); IEEE DOI [10.1109/IJCNN54540.2023.10191584](https://doi.org/10.1109/IJCNN54540.2023.10191584)
- UFPR-ALPR is split 40/40/20 with test results reported per vehicle (60 test vehicles), i.e. at the vehicle level. The split is balanced by camera, vehicle type, LP colour, characters and distance. — [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)
- AOLP has no standard split. A common protocol trains on two subsets (e.g. AC+LE) and tests on the third (RP), which is effectively a scenario-held-out split. — search excerpts summarising [AOLP usage](https://arxiv.org/pdf/1808.08410)

### Inferences (recommended protocol)
1. Assign every image a `plate_text` and `track_id`/`vehicle_id`. Split with group-aware splitting (e.g. scikit-learn `GroupShuffleSplit` on plate_text), so that no plate string appears in more than one split.
2. For self-collected video, split by **recording session (day)**, never by frame. Consecutive frames are near-duplicates.
3. Keep a **"locked" test set** (e.g. a different gate/day/camera) that is touched only once, for final numbers.
4. Run a perceptual-hash (pHash/dHash) near-duplicate check between splits for downloaded datasets, especially augmented ones like NPDS.
5. When comparing against the literature on CCPD/AOLP, report results on Laroca's fair splits as well as the original splits.

### Gaps
- Exact counts of near-duplicates and the magnitude of the accuracy drops in the "Do We Train on Test Data?" paper were not extracted (the project page does not list them; the PDF was not read in full).

---

## Q5. Which augmentations and synthetic data are appropriate for plates?

### Takeaway
Use photometric and geometric augmentations that mimic real capture conditions (brightness/contrast, blur, motion blur, small rotation/perspective, noise, JPEG compression). **Disable horizontal flipping**, which Ultralytics enables by default. Synthetic plates are strongly supported by recent literature, especially when real data is scarce.

### Cited Findings
- **Ultralytics defaults:** `fliplr=0.5` (horizontal flip on 50% of images), `flipud=0`, `mosaic=1`, `hsv_h=0.015`, `hsv_s=0.7`, `hsv_v=0.4`, `degrees=0`, `translate=0.1`, `scale=0.5`, `shear=0`, `perspective=0`, `close_mosaic=10`. — [Ultralytics Train docs](https://docs.ultralytics.com/modes/train/)
- UFPR-ALPR work used **negative (inverted) plates** to double the data, simulating different plate colour schemes. It also flipped characters that are flip-invariant (0, 1, 8), but reported that flipped characters "only improved letter recognition, hampering digit recognition" on SSIG. Flipping is therefore risky even for symmetric characters. — [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)
- Laroca et al. (IET Intelligent Transport Systems, 2025; arXiv 2601.07671) evaluated **16 OCR models on 12 public datasets**. Adding large amounts of synthetic data (template-based rendering, character permutation, GAN) **substantially improved performance in both intra- and cross-dataset settings**, each method contributed, and combining them was synergistic. Strong results were reported with only small fractions of the original real training data. — [arXiv 2601.07671](https://arxiv.org/abs/2601.07671)
- Wang et al. (2017) generated plates with graphics scripts and refined them with a GAN, reporting a **+7.5 percentage-point** recognition gain over a strong baseline with moderate real data (Chinese plates). — [arXiv 1707.03124](https://ar5iv.arxiv.org/html/1707.03124)
- Indian truck-plate work used rule-based synthetic plates (yellow background, many fonts, state/district codes) partly to cover state and district codes that were rare or missing in real data. — search excerpt of [arXiv 2211.13194](https://arxiv.org/pdf/2211.13194)
- Diffusion models have been proposed for synthetic plates, motivated by privacy limits on public data (Ukrainian plates). — [arXiv 2501.03374](https://arxiv.org/html/2501.03374v1)
- Cross-dataset drops are attributed largely to differences in **character fonts** and LP-specific patterns (emblems, lines). — [Laroca et al. 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)

### Inferences (recommendations)
- **Detector (YOLO):** set `fliplr=0.0`. A flip mirrors plate characters. The detector box itself is not wrong after flipping, but mirrored text adds unrealistic training patterns, and the same pipeline is easily reused for OCR crops. Keep mosaic and HSV jitter. Add small `degrees` (≈5–10), `perspective` (≈0.0005) and `shear` to mimic camera angles.
- **OCR crops:** use random brightness/contrast/gamma, Gaussian and motion blur, Gaussian noise, JPEG compression, small rotation (±5–10°), small perspective warps, random crop padding (simulating imperfect detector boxes), and simulated night (low gain + noise). **No horizontal or vertical flips.**
- **Synthetic Indian plates:** render strings that follow the Indian format (state code, RTO code, series, number), with white, yellow and green backgrounds, one-line and two-line layouts, and HSRP-style fonts. Then train on synthetic + real and evaluate only on real data. This is a well-supported, low-cost academic contribution.
- Use photometric augmentation libraries (e.g. Albumentations) for OCR crops.

### Gaps
- Specific accuracy numbers from Laroca 2025/2026 (the fractions of real data needed) were not extracted from the full paper.
- No verified study of GAN- or diffusion-generated **Indian** plates was found.

---

## Q6. How do we fine-tune the detector (YOLO) and the OCR models, and what compute is needed?

### Takeaway
Fine-tune from pretrained weights rather than training from scratch. Ultralytics makes detector fine-tuning a few lines of configuration. For OCR, the realistic options are fine-tuning a plate-specific model (fast-plate-ocr), fine-tuning PaddleOCR's recognizer, or using a pretrained scene-text model (e.g. PARSeq) as a baseline. Free Kaggle/Colab GPUs are generally sufficient for datasets of this size.

### Cited Findings
- **Ultralytics:** load a pretrained checkpoint (e.g. `yolo26n.pt`) to fine-tune, or a YAML to train from scratch. Defaults are `epochs=100`, `imgsz=640`, `batch=16`, `patience=100`, `pretrained=True`. `freeze` can freeze the first N layers for transfer learning. — [Ultralytics Train docs](https://docs.ultralytics.com/modes/train/)
- **fast-plate-ocr:** provides pre-trained plate OCR models and tools to train or **fine-tune** OCR on your own plate dataset, using Keras 3 (TensorFlow/JAX/PyTorch backends) with ONNX Runtime inference. Models can be exported to CoreML/TFLite. A "global" model was reported as trained on 85k+ plates from 65+ countries. It is the default OCR backend of FastALPR. — [GitHub ankandrew/fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr); [PyPI](https://pypi.org/project/fast-plate-ocr); [docs](https://ankandrew.github.io/fast-plate-ocr/1.0/training/intro); [fast-alpr](https://pypi.org/project/fast-alpr/)
- **PaddleOCR recognition fine-tuning:** download a pretrained recognition model (e.g. `en_PP-OCRv3_rec_train`) and pass it via `-o Global.pretrained_model=...` to `tools/train.py`. Use a custom character dictionary (for plates: 0–9 and A–Z) and set `image_shape` (e.g. [3, 48, 320]). Check that config paths match the installed version, because the docs differ between 2.x and 3.x. — [PaddleOCR docs](https://paddlepaddle.github.io/PaddleOCR/main/en/ppocr/model_train/recognition.html); [v3.x docs](https://www.paddleocr.ai/main/en/version2.x/ppocr/model_train/recognition.html)
- **PARSeq** (scene-text recogniser) plus YOLOv7 was used for Indian truck plates, reporting 95.82% on their own dataset. — [arXiv 2211.13194](https://arxiv.org/abs/2211.13194)
- **Free GPU compute (Kaggle):** most sources describe a ~30 GPU-hours/week quota that resets weekly, with 9–12 hour session limits. Hardware is reported as 2×T4 (16 GB each) or a single P100. One secondary source claims P100 was retired on 15 Sep 2026 (unverified). Check the quota shown on your own account. — [NVIDIA blog](https://developer.nvidia.com/blog/how-kaggle-makes-gpus-accessible-to-5-million-data-scientists/); [Notre Dame course note](https://www3.nd.edu/~dchiang/teaching/nlp/2023/kaggle.html); [Paperspace comparison](https://blog.paperspace.com/gradient-kaggle-notebook-comparison/) (sources partly dated and conflicting)
- The Indian_LPR baselines ran at 12–14 FPS on an RTX 2070 at 1080p. Laroca's YOLO-based system ran at ~35–47 FPS on a Titan XP. Real-time ALPR on a mid-range GPU is therefore well established. — [Indian_LPR](https://github.com/sanchit2843/Indian_LPR); [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)

### Inferences (practical training plan)
- **Detector:** fine-tune `yolo11n` or `yolo26n` (nano/small) at `imgsz=640` (or 960/1280 if plates are tiny in wide-angle gate footage) for ~50–150 epochs with early stopping (`patience` ≈ 20–30) and `fliplr=0`. For 5–20k images, expect roughly 1–4 T4 GPU-hours. This is an estimate, not a benchmark, so measure it yourselves.
- **OCR:** start with three baselines out of the box (EasyOCR, PaddleOCR, fast-plate-ocr global model) on your real Indian test crops. Then fine-tune the most promising one (fast-plate-ocr is plate-specific and lightweight; PaddleOCR is more general) on real + synthetic Indian crops. OCR crops are small (e.g. 64×128 to 48×320), so OCR training is much cheaper than detection.
- Save checkpoints to Kaggle datasets or Google Drive, because sessions time out.
- Fix and record random seeds, and run important configurations with 2–3 seeds to report mean ± std.

### Gaps
- No official Kaggle or Colab quota page was fetched. Quota figures are approximate.
- The license of the fast-plate-ocr repository was not confirmed in this session (check the LICENSE file).
- No verified benchmark of EasyOCR vs PaddleOCR vs fast-plate-ocr on Indian plates was found. This is a measurement the team can produce.

---

## Q7. Would collecting our own dataset (e.g. a campus gate) help? Ethics?

### Takeaway
Yes. A self-collected, condition-tagged Indian test set (and ideally a video-track set) is probably the single most valuable addition. It is the only way to measure true deployment performance, it allows a clean location- and day-held-out test, and it fills the documented gap in public Indian data. It must be done with institutional permission, notice, data minimisation and secure storage.

### Cited Findings
- Cross-dataset generalisation is poor. The average recognition rate fell from **82.4% (traditional split) to 74.5% (leave-one-dataset-out)**, AOLP fell from 90.8% to 62.7%, and EnglishLP from 80.4% to 63.6%. Results on public sets therefore do not transfer automatically to a new camera or location. — [Laroca et al. 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)
- The Indian_LPR authors withheld their dataset because they were still reviewing the legal side of releasing Indian road data. — [Indian_LPR](https://github.com/sanchit2843/Indian_LPR)
- Dataset creators commonly anonymise: RodoSol-ALPR blurred faces, and IDD-3D blurred faces and plates. — [Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267); [IDD-3D](https://arxiv.org/pdf/2210.12878)
- UFPR-ALPR is distributed "subject to privacy restrictions", for academic non-commercial use under a license agreement. — [arXiv 1802.09567](https://arxiv.org/pdf/1802.09567v2); [UFPR page](https://web.inf.ufpr.br/vri/?p=1562)

### Inferences
- **Recommended minimum own data:** about 1,000–3,000 gate images from several days, times of day and weather conditions, plus about 50–200 short video tracks (vehicles passing). Label boxes, plate text and condition tags. Use it mainly as a **held-out test set**, and optionally a small fine-tuning set from *different* days.
- **Ethics checklist (recommendation, not legal advice):** get written permission from college administration and security; put up visible signage at the capture point; collect only what is needed; blur faces; store data on access-controlled college storage; do not publish raw plate images or plate–person linkages; define retention and deletion; and get faculty/ethics-committee sign-off. India's Digital Personal Data Protection Act, 2023 is relevant context. The legal section of the main report should verify its applicability.

### Gaps
- I did not research Indian legal requirements (DPDP Act 2023/Rules) in this session. This is covered elsewhere or still needs verification.

---

## Q8. What are the evaluation metrics and how are they defined (with equations)?

### Takeaway
Evaluate each stage separately (detection: P/R/F1/IoU/mAP; OCR: character accuracy/CER and exact-match plate accuracy on ground-truth crops) **and** end-to-end (exact plate string per vehicle or image), plus per-stage latency and FPS. End-to-end accuracy is bounded by the product of stage accuracies, so errors compound.

### Cited Findings
- **IoU** quantifies overlap between predicted and ground-truth boxes. **Precision** is the proportion of true positives among positive predictions. **Recall** is the proportion of true positives among all actual positives. **F1** is the harmonic mean of P and R. **AP** is the area under the P–R curve (Ultralytics samples 101 recall points with interpolated precision). **mAP50** is mAP at IoU 0.50. **mAP50-95** averages over IoU thresholds 0.50–0.95 in 0.05 steps. Ultralytics reports per-image preprocess / inference / postprocess times in ms. — [Ultralytics performance metrics](https://docs.ultralytics.com/guides/yolo-performance-metrics/)
- **CER** is based on Levenshtein distance, the minimum number of character substitutions (S), deletions (D) and insertions (I) needed to turn the ground truth into the prediction: CER = (S + D + I) / N, where N is the number of reference characters. CER can exceed 100% because of insertions. CER is comparable across papers only under the same normalisation (case, punctuation). — [Towards Data Science (Leung)](https://towardsdatascience.com/evaluating-ocr-output-quality-with-character-error-rate-cer-and-word-error-rate-wer-853175297510); [arXiv 2507.18264](https://arxiv.org/pdf/2507.18264)
- ALPR literature usually reports **recognition rate = exact match of all characters**. Laroca et al. report "All correct" and "≥ 6 characters correct" (partial credit), and detection is correct at IoU ≥ 0.5. — [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)
- Frame-level vs vehicle-level reporting matters. On SSIG, a frame-weighted rate means vehicles with more frames weigh more, and the paper's reported fractions are inconsistent with its headline percentages because of this. — [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)
- Plate-level AP at IoU 0.5 was the detection metric in the Indian_LPR paper, alongside character accuracy and FPS. — [Indian_LPR](https://github.com/sanchit2843/Indian_LPR)

### Equations (standard definitions; the CER and detection definitions are cited above)

- IoU(B_p, B_gt) = |B_p ∩ B_gt| / |B_p ∪ B_gt|
- Precision = TP / (TP + FP); Recall = TP / (TP + FN); F1 = 2·P·R / (P + R)
- AP = ∫₀¹ p_interp(r) dr (approximated with 101 recall points in Ultralytics/COCO); mAP@0.5:0.95 = (1/10) Σ_{t ∈ {0.50,…,0.95}} AP_t
- CER = (S + D + I) / N; Character accuracy ≈ 1 − CER (or, for equal-length aligned strings, correct characters / total characters. State which definition you use.)
- Plate exact-match accuracy = (# plates whose predicted string == ground-truth string) / (# plates)
- End-to-end accuracy = (# ground-truth plates both detected (IoU ≥ 0.5) **and** read exactly) / (# ground-truth plates). False detections reported separately (e.g. as a false-read rate).
- Error compounding (approximate, assuming independence): A_e2e ≈ Recall_det × A_OCR|detected (× A_validation, if the format check rejects reads). For example, 0.95 × 0.90 ≈ 0.855.
- Latency: T_total = T_capture + T_preprocess + T_detect + T_crop/rectify + T_OCR + T_postprocess/validate + T_DB. FPS = 1000 / T_total(ms) for sequential processing. Report mean and p95, with warm-up runs excluded.

### Inferences
- Report OCR **twice**: on ground-truth crops (isolates OCR quality) and on detector crops (realistic). The gap between them shows how much detection quality, including loose or tight boxes, hurts OCR.
- In an access-control setting, false accepts (reading a wrong but valid plate) are worse than rejections. Report the confusion between "correct read", "wrong read" and "no read / rejected", not only accuracy.
- Report all metrics per condition subset (see Q9) and at both frame and vehicle (track) level.

### Gaps
- I did not fetch the COCO evaluation page directly. AP and mAP definitions here rely on the Ultralytics docs, which describe the same COCO-style averaging.

---

## Q9. What are the common failure cases, and how does the literature measure robustness?

### Takeaway
The dominant failure sources are font and layout shift, low resolution, blur, night/lighting, viewing angle, occlusion and dirt, two-line or non-standard plates, and look-alike characters (0/O, 1/I, 8/B). The literature measures robustness mainly by **attribute-tagged subsets** (CCPD sub-datasets, AOLP scenario subsets, RodoSol day/night and vehicle type) and by **cross-dataset** testing.

### Cited Findings
- CCPD provides per-image annotations of tilt, blur and brightness and is organised into challenge sub-datasets. — [CCPD ECCV 2018](https://openaccess.thecvf.com/content_ECCV_2018/papers/Zhenbo_Xu_Towards_End-to-End_License_ECCV_2018_paper.pdf); [GitHub](https://github.com/detectRecog/CCPD)
- AOLP subsets represent increasingly unconstrained scenarios: AC has a narrow range of variation, while LE and RP (road patrol, arbitrary viewpoints and distances) are wider. — search excerpts on [AOLP](https://github.com/AvLab-CV/AOLP)
- RodoSol-ALPR covers day/night, clear/rain, multiple lanes, varying distances, and cars vs motorcycles. The best model scored under 70%. — [Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)
- Cross-dataset errors are largely attributed to **font differences** and LP-specific patterns such as emblems and lines. No single model was best across all datasets; six different models ranked best on at least one dataset. — [Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)
- Indian-specific difficulties include hand-painted plates and varied fonts, especially on commercial trucks. — [arXiv 2211.13194](https://arxiv.org/abs/2211.13194); [VisionPlate_ANPR](https://ieee-dataport.org/documents/visionplateanpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset)
- Format-specific post-processing helps with look-alike characters. Sighthound's output had to be adjusted to the Brazilian format (e.g. swapping 0 and O) for fair comparison, and a plate-database query added +7.8 points in Gonçalves et al. — [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567); [Gonçalves et al., ITSC 2016](https://homepages.dcc.ufmg.br/~william/papers/paper_2016_ITSC.pdf)
- Perspective rectification (4-point vs 2-point crop) improved Indian character accuracy by 9.3 points (66.3 to 75.6). — [Indian_LPR](https://github.com/sanchit2843/Indian_LPR)
- Very low-resolution plates remain hard even with super-resolution. On UFPR-SR-Plates, the best fusion raised recognition from 29.9% to 42.3%. — [arXiv 2505.06393](https://arxiv.org/pdf/2505.06393v1.pdf)
- Multi-frame voting cannot fix **systematic** errors (a plate misread the same way in nearly every frame). — [arXiv 2607.03131](https://arxiv.org/pdf/2607.03131)

### Inferences
- Define a condition taxonomy for your test set (day/night, blur yes/no, angle bucket, distance/plate height in pixels, plate type: private/commercial/EV/HSRP/non-standard, one-line/two-line, occluded/dirty) and report metrics per bucket in a table or heatmap.
- Plate pixel height (e.g. < 20 px, 20–40 px, > 40 px) is an objective, easy-to-compute difficulty axis.

### Gaps
- No public Indian dataset with condition tags was found, so condition-stratified Indian results must come from the team's own data.

---

## Q10. Which realistic academic experiments should the team run?

### Takeaway
A strong project is defined by its **experiments**, not just its pipeline. Recommended: OCR engine comparison, preprocessing ablation, rectification ablation, syntax/format-correction ablation, single-frame vs multi-frame voting, synthetic-data ablation, cross-dataset generalisation, condition-stratified evaluation, and CPU vs GPU latency. All of these are directly supported by published protocols.

### Cited Findings (evidence that these experiments are meaningful)
- **Multi-frame voting:** Laroca et al. built the final plate from the most frequent character per position across frames. With temporal redundancy, end-to-end recognition rose from **64.89% to 78.33%** on UFPR-ALPR and from **85.45% to 93.53%** on SSIG. On UFPR-ALPR this beat Sighthound (56.67%) and OpenALPR (70.00%) under the same protocol (the commercial systems were untuned). — [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)
- Gonçalves, Menotti & Schwartz (ITSC 2016) reported a **+15.3 percentage-point** vehicle recognition gain from temporal redundancy and **+7.8** more from querying a plate database, for 89.6% on 300 vehicles. — [ITSC 2016 paper](https://homepages.dcc.ufmg.br/~william/papers/paper_2016_ITSC.pdf)
- A 2026 study reported temporal voting raising exact-match accuracy from 66.7% (best single frame) to 81.8% on 33 clips. This is a small sample. — [arXiv 2607.03131](https://arxiv.org/pdf/2607.03131)
- **Cross-dataset protocol:** leave-one-dataset-out on 9 datasets with 12 OCR models showed significant drops (82.4% to 74.5% on average). The authors argue that evaluating on many datasets is essential. — [Laroca 2022](https://ar5iv.labs.arxiv.org/html/2201.00267)
- **Synthetic data ablation:** 16 OCR models on 12 datasets showed synthetic data helps both intra- and cross-dataset, and its benefit is largest when real data is limited. — [arXiv 2601.07671](https://arxiv.org/abs/2601.07671)
- **Rectification ablation:** 4-point vs 2-point cropping, 75.6 vs 66.3 character accuracy on Indian plates. — [Indian_LPR](https://github.com/sanchit2843/Indian_LPR)
- **Fair splits:** model rankings can change when near-duplicates are removed, so report on fair splits. — [arXiv 2304.04653](https://arxiv.org/abs/2304.04653v1)
- **Speed reporting:** report the hardware and resolution with FPS (e.g. RTX 2070 at 1920×1080, Titan XP). — [Indian_LPR](https://github.com/sanchit2843/Indian_LPR); [arXiv 1802.09567](https://ar5iv.labs.arxiv.org/html/1802.09567)

### Inferences — proposed experiment matrix (recommendation)

| # | Experiment | Independent variable | Metrics | Data |
|---|---|---|---|---|
| E1 | Detector comparison | YOLO n vs s; imgsz 640 vs 960; with/without `fliplr` | P, R, F1, mAP50, mAP50-95, ms/img | Indian detection sets + own test |
| E2 | OCR engine comparison | EasyOCR vs PaddleOCR vs fast-plate-ocr (pretrained) vs fine-tuned | Exact-match, CER, ms/crop | GT crops of own Indian test set |
| E3 | Preprocessing ablation | none / grayscale / CLAHE / denoise / upscale / deskew | Exact-match, CER | Same crops |
| E4 | Rectification ablation | axis-aligned box crop vs 4-corner perspective warp | Exact-match, CER | Crops with corner labels |
| E5 | Syntax/format correction | raw OCR vs regex validation vs position-aware char mapping (O↔0, I↔1, B↔8, S↔5) vs state/RTO code whitelist | Exact-match, false-read rate, rejection rate | Same |
| E6 | Single-frame vs multi-frame | 1 frame vs majority vote over N frames (N = 3, 5, 10) vs confidence-weighted vote | Vehicle-level exact-match | Own video tracks (or UFPR-ALPR) |
| E7 | Synthetic data | real only vs real + synthetic vs synthetic only; vary real fraction (10/25/50/100%) | Exact-match, CER | Own real test only |
| E8 | Cross-dataset | train on public Indian data, test on own gate data (and vice versa); optionally pretrain on CCPD/RodoSol | All of the above | Multiple |
| E9 | Condition-stratified | day/night, blur, angle, plate height, plate type, 1-line/2-line | Per-bucket exact-match | Own tagged test |
| E10 | Latency | CPU (laptop) vs GPU (T4); ONNX vs PyTorch; per-stage breakdown | mean/p95 ms per stage, FPS | 500+ frames |

- Report each with mean ± std over ≥ 3 seeds where training is involved, and use group-aware (plate-ID) splits throughout.
- E5, E6, E7 and E9 are the most distinctive contributions for an Indian B.Tech project. They go beyond "YOLO + OCR", are cheap to run, and are grounded in published methodology.

### Gaps
- No published benchmark of EasyOCR/PaddleOCR/fast-plate-ocr on Indian plates was found, so E2 would be original measurement.
- I did not find published numbers isolating the effect of regex/format correction specifically on Indian plates.
