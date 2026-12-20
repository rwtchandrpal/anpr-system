# Literature Review: Automatic License/Number Plate Recognition (ALPR/ANPR), with emphasis on 2021+ and Indian plates

**How the papers were checked (as of 20 Dec 2026).** Each paper marked **VERIFIED** had its title, authors, year and venue confirmed in an official registry or publisher record: the Crossref DOI record, the DataCite record for the arXiv DOI (10.48550/arXiv.*), CVF Open Access (ECCV 2018), or OpenAlex. The "Main findings" column uses **only** numbers that appear in the abstract returned by those records. Results that are only in a paper's full text were **not** read and are not quoted. Anything seen only in search snippets is marked **UNCERTAIN**. "Venue" is the publisher record or, for arXiv preprints, the "Accepted at …" note the authors put on arXiv. Where the only venue evidence is that note, the table says so.

Paper IDs (P1…P30) are used again in the gap analysis.

---

## Q1. Foundational / high-impact ALPR papers (pre-2021, still the baseline everyone cites)

### Takeaway
All six requested foundational papers exist and were checked. Together they set up the standard pipeline that a student team will rebuild:
- **Detect the plate:** YOLO (Laroca), or detect and unwarp a tilted plate (WPOD-Net).
- **Read it without cutting it into characters first** ("segmentation-free"): CRNN with CTC, or LPRNet.
- **Train and test on large public data:** CCPD.

These papers also show the limits that matter for India: most use Chinese, Brazilian or other single-region data and mostly one-line plates.

### Table-ready entries

| ID | Title | Authors | Year | Venue | Objective | Techniques | Dataset(s) | Main findings (verified from abstract) | Limitations (noted) | Link | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | License Plate Detection and Recognition in Unconstrained Scenarios | Sérgio Montazzolli Silva, Cláudio Rosito Jung | 2018 | ECCV 2018 (LNCS) | ALPR when the plate is strongly distorted by oblique (side-on) views | WPOD-Net, a CNN that detects and **rectifies** (unwarps) several distorted plates in one image, followed by an OCR stage | Manual annotations released for a challenging multi-region set | Performs similarly to commercial systems on traditional datasets. Outperforms academic and commercial approaches on challenging datasets, with no per-scenario tuning | Abstract gives no numbers. Single-frame. Not tested on Indian plates | [DOI 10.1007/978-3-030-01258-8_36](https://doi.org/10.1007/978-3-030-01258-8_36) · [CVF OA](https://openaccess.thecvf.com/content_ECCV_2018/html/Sergio_Silva_License_Plate_Detection_ECCV_2018_paper.html) | VERIFIED |
| P2 | A Robust Real-Time Automatic License Plate Recognition Based on the YOLO Detector | Rayson Laroca, Evair Severo, Luiz A. Zanlorensi, Luiz S. Oliveira, Gabriel Resende Gonçalves, William Robson Schwartz, David Menotti | 2018 | IJCNN 2018 (IEEE) | Robust real-time ALPR | YOLO-based CNNs fine-tuned for each stage. Two-stage character segmentation and recognition. Augmentation with inverted plates and flipped characters | SSIG (2,000 frames, 101 videos). Introduces **UFPR-ALPR** (150 videos, 4,500 frames, moving camera, cars/motorcycles/buses/trucks) | 93.53% recognition at 47 FPS on SSIG, against Sighthound 89.80% and OpenALPR 93.03% (previous best result 81.80%). Commercial trial versions scored **below 70%** on UFPR-ALPR | Brazilian plates. Uses a character-segmentation stage | [DOI 10.1109/IJCNN.2018.8489629](https://doi.org/10.1109/IJCNN.2018.8489629) · [arXiv 1802.09567](https://arxiv.org/abs/1802.09567) | VERIFIED |
| P3 | An efficient and layout-independent automatic license plate recognition system based on the YOLO detector | Rayson Laroca, Luiz A. Zanlorensi, Gabriel R. Gonçalves, Eduardo Todt, William Robson Schwartz, David Menotti | 2021 (published 21 Feb 2021; arXiv 2019) | IET Intelligent Transport Systems | ALPR that works across plate layouts (regions) | YOLO detects the plate and **classifies its layout in the same step**. Layout-specific post-processing rules fix the OCR output. Heavy augmentation | 8 public datasets from 5 regions. Released 38,351 bounding boxes on 6,239 images | **96.9%** average end-to-end recognition across 8 datasets. Beat previous work and commercial systems on ChineseLP, OpenALPR-EU, SSIG-SegPlate and UFPR-ALPR. Real time on a high-end GPU, even with 4 vehicles in the scene | Needs a high-end GPU for the stated FPS. The layout rules are hand-written | [DOI 10.1049/itr2.12030](https://doi.org/10.1049/itr2.12030) · [arXiv 1909.01754](https://arxiv.org/abs/1909.01754) | VERIFIED |
| P4 | Towards End-to-End License Plate Detection and Recognition: A Large Dataset and Baseline (**CCPD**) | Zhenbo Xu, Wei Yang, Ajin Meng, Nanxue Lu, Huan Huang, Changchun Ying, Liusheng Huang | 2018 | ECCV 2018 (LNCS) | Large public dataset plus a joint detect-and-recognise model | One network predicts the plate box and reads the number together | **CCPD**: over 250k unique car images from a roadside parking company, with plate-corner (vertex) annotations | Over 61 fps and 98.5% accuracy on relatively high-resolution images | Chinese plates from a single source (parking company). Later shown to contain near-duplicates (see P7) | [DOI 10.1007/978-3-030-01261-8_16](https://doi.org/10.1007/978-3-030-01261-8_16) · [CVF OA](https://openaccess.thecvf.com/content_ECCV_2018/html/Zhenbo_Xu_Towards_End-to-End_License_ECCV_2018_paper.html) | VERIFIED |
| P5 | LPRNet: License Plate Recognition via Deep Neural Networks | Sergey Zherzdev, Alexey Gruzdev | 2018 | arXiv preprint (no peer-reviewed venue found) | Real-time plate OCR without character segmentation | Lightweight CNN only (no RNN), trained end-to-end with CTC | Chinese plates | Up to 95% accuracy. 3 ms/plate on a GTX 1080 and 1.3 ms/plate on an i7-6700K CPU. Claims to be the first real-time LPR without RNNs | Preprint only. Chinese one-line plates | [arXiv 1806.10447](https://arxiv.org/abs/1806.10447) | VERIFIED (exists, arXiv only) |
| P6 | An End-to-End Trainable Neural Network for Image-Based Sequence Recognition and Its Application to Scene Text Recognition (**CRNN**) | Baoguang Shi, Xiang Bai, Cong Yao | 2017 (arXiv 2015) | IEEE TPAMI | General scene-text sequence recognition | CNN features, then a recurrent (BiLSTM) sequence model, then CTC transcription. No character segmentation. Handles any sequence length | IIIT-5K, SVT, ICDAR | Better than earlier methods on those benchmarks. End-to-end trainable, lexicon-free, small model | Not specific to plates. Reads one line, so two-line plates must be split or rearranged first | [DOI 10.1109/TPAMI.2016.2646371](https://doi.org/10.1109/TPAMI.2016.2646371) · [arXiv 1507.05717](https://arxiv.org/abs/1507.05717) | VERIFIED |
| P7 | An End-to-End Neural Network for Multi-line License Plate Recognition | Yu Cao, Huiyuan Fu, Huadong Ma | 2018 | ICPR 2018 (IEEE) | Recognising **multi-line** plates | Not read (metadata only) | Not read | Not read | — | [DOI 10.1109/ICPR.2018.8546200](https://doi.org/10.1109/ICPR.2018.8546200) | VERIFIED (exists; contents not read) |

### Cited Findings
- WPOD-Net detects **and rectifies** several distorted plates per image and does well on oblique views without per-scenario tuning — [CVF OA, Silva & Jung ECCV 2018](https://openaccess.thecvf.com/content_ECCV_2018/html/Sergio_Silva_License_Plate_Detection_ECCV_2018_paper.html)
- CCPD has over 250k unique images with vertex annotations. The baseline reached over 61 fps and 98.5% accuracy — [CVF OA, Xu et al. ECCV 2018](https://openaccess.thecvf.com/content_ECCV_2018/html/Zhenbo_Xu_Towards_End-to-End_License_ECCV_2018_paper.html)
- Laroca 2018: 93.53% at 47 FPS on SSIG. Commercial systems scored below 70% on the new UFPR-ALPR dataset — [arXiv 1802.09567](https://arxiv.org/abs/1802.09567)
- Laroca 2021 (IET ITS): 96.9% average end-to-end across 8 datasets and 5 regions, with joint detection and layout classification — [DOI 10.1049/itr2.12030](https://doi.org/10.1049/itr2.12030)
- LPRNet: up to 95% on Chinese plates, 1.3 ms/plate on CPU, no RNN — [arXiv 1806.10447](https://arxiv.org/abs/1806.10447)
- CRNN joins CNN, RNN and CTC, works without character segmentation, and has 3,953 citations according to OpenAlex — [DOI 10.1109/TPAMI.2016.2646371](https://doi.org/10.1109/TPAMI.2016.2646371); [OpenAlex](https://api.openalex.org/works/doi:10.1109/TPAMI.2016.2646371)
- A multi-line plate recognition paper exists at ICPR 2018 (Cao, Fu, Ma) — [Crossref DOI 10.1109/ICPR.2018.8546200](https://doi.org/10.1109/ICPR.2018.8546200)

### Inferences
- The obvious student baseline (YOLO detection, then CRNN or LPRNet reading) is already reproducible from P2–P6. It cannot be presented as a novel contribution.
- P3's idea of "classify the layout, then apply layout-specific rules" carries over directly to Indian one-line versus two-line plates. It is a clean, justifiable design choice.
- The very high accuracies (98.5% on CCPD, 96.9% across datasets) are within-dataset results. Q2 (P8–P10) shows they overstate real-world accuracy.

### Gaps
- I did not read the WPOD-Net or ICPR multi-line full texts, so neither has numbers here.
- LPRNet has no peer-reviewed venue that I could find. It is cited widely as an arXiv preprint.

---

## Q2. Recent work (2021–2026): evaluation rigour, super-resolution and multi-frame, transformers and VLMs, edge deployment

### Takeaway
The most important recent finding is about **evaluation**, not new architectures. Laroca et al. show three problems:
- Popular LPR datasets have **near-duplicates** shared between training and test splits, which inflates accuracy.
- Models **generalise poorly across datasets**.
- Each dataset has a recognisable "signature" that models exploit.

Other active strands:
- super-resolution and **multi-frame fusion** for low-quality images;
- **transformer and language-model** recognisers that learn plate syntax;
- **vision-language models (VLMs)** as zero-shot readers or fallbacks;
- edge and embedded deployment.

### Table-ready entries — evaluation and generalisation

| ID | Title | Authors | Year | Venue | Objective | Techniques | Dataset(s) | Main findings (verified) | Limitations | Link | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P8 | On the Cross-dataset Generalization in License Plate Recognition | Rayson Laroca, Everton V. Cardoso, Diego R. Lucio, Valter Estevam, David Menotti | 2022 | VISAPP 2022 (arXiv note) | Check whether within-dataset results show how well models generalise | Compares a traditional split with leave-one-dataset-out testing for **12 OCR models** on **9 public datasets** | 9 public sets. Introduces a dataset with Mercosur plates and many motorcycles (believed to be RodoSol-ALPR; the name is not in the abstract and was not checked) | **Accuracy drops significantly on most datasets** under leave-one-dataset-out testing. Traditional splits are a poor indicator of generalisation | Brazilian and Chinese data. No Indian data | [arXiv 2201.00267](https://arxiv.org/abs/2201.00267) | VERIFIED |
| P9 | A First Look at Dataset Bias in License Plate Recognition | Rayson Laroca, Marcelo Santos, Valter Estevam, Eduardo Luz, David Menotti | 2022 | SIBGRAPI 2022 (arXiv note) | Measure dataset bias in LPR | A lightweight classifier predicts which dataset a plate image came from | 8 datasets (4 Brazilian, 4 Chinese) | Source dataset predicted with **more than 95% accuracy**, so each dataset has an identifiable "signature". Models probably exploit it at the cost of generalisation | Analysis paper. No new LPR method | [arXiv 2208.10657](https://arxiv.org/abs/2208.10657) | VERIFIED |
| P10 | Do We Train on Test Data? The Impact of Near-Duplicates on License Plate Recognition | Rayson Laroca, Valter Estevam, Alceu S. Britto Jr., Rodrigo Minetto, David Menotti | 2023 | IJCNN 2023 (arXiv note) | Measure how near-duplicate plates in train and test splits bias LPR results | Retrain and test **six** models on duplicate-free ("fair") splits | The two most popular LPR datasets (named in the full paper as AOLP and CCPD; not confirmed from the abstract) | **Recognition rate drops substantially** under fair splits. In one dataset the **ranking of models changed considerably**. Duplicate lists and fair splits are public | Abstract gives no exact percentages | [arXiv 2304.04653](https://arxiv.org/abs/2304.04653) · [supp](https://raysonlaroca.github.io/supp/lpr-train-on-test/) | VERIFIED |
| P11 | Leveraging Model Fusion for Improved License Plate Recognition | Rayson Laroca, Luiz A. Zanlorensi, Valter Estevam, Rodrigo Minetto, David Menotti | 2023 | CIARP 2023 (arXiv note) | Check whether combining several OCR models helps | Fuses up to **12** models by highest confidence or by majority vote | Several datasets, within and across datasets | Fusion gives large gains and lowers the chance of poor results on any one dataset. Fusing **4–6** models gives the best speed/accuracy balance | More compute per plate | [arXiv 2309.04331](https://arxiv.org/abs/2309.04331) | VERIFIED |

### Table-ready entries — super-resolution and multi-frame / temporal

| ID | Title | Authors | Year | Venue | Objective | Techniques | Dataset(s) | Main findings (verified) | Limitations | Link | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P12 | Combining Attention Module and Pixel Shuffle for License Plate Super-Resolution | Valfride Nascimento, Rayson Laroca, Jorge de A. Lambert, William Robson Schwartz, David Menotti | 2022 | SIBGRAPI 2022 (arXiv note) | Rebuild plates from low-resolution, low-quality images | Single-image super-resolution (SR) with attention/transformer blocks and PixelShuffle. The loss uses LPR predictions | Synthetic low-resolution images made by heavy noise on high-resolution plates | Beat the baselines quantitatively and qualitatively | Degradation is synthetic | [arXiv 2210.16836](https://arxiv.org/abs/2210.16836) | VERIFIED |
| P13 | Super-Resolution of License Plate Images Using Attention Modules and Sub-Pixel Convolution Layers | Same group (Nascimento, Laroca, Lambert, Schwartz, Menotti) | 2023 | arXiv (journal venue not confirmed in metadata) | Extended version of P12 | Attention and transformer modules, PixelShuffle, OCR-feature loss | Synthetic low-resolution images (SSIM < 0.10) from two public datasets | Beats existing methods on these synthetic images | Synthetic degradation | [arXiv 2305.17313](https://arxiv.org/abs/2305.17313) | VERIFIED (venue UNCERTAIN) |
| P14 | Enhancing License Plate Super-Resolution: A Layout-Aware and Character-Driven Approach (**LCDNet**) | Valfride Nascimento, Rayson Laroca, Rafael O. Ribeiro, William Robson Schwartz, David Menotti | 2024 | SIBGRAPI 2024 (arXiv note) | Reconstruct characters better | New loss called LCOFL. Deformable convolutions. GAN training with an OCR model as the discriminator | — | Clear gains in character reconstruction over two state-of-the-art methods | — | [arXiv 2408.15103](https://arxiv.org/abs/2408.15103) | VERIFIED |
| P15 | Toward Advancing License Plate Super-Resolution in Real-World Scenarios: A Dataset and Benchmark (**UFPR-SR-Plates**) | Valfride Nascimento, Gabriel E. Lima, Rafael O. Ribeiro, William Robson Schwartz, Rayson Laroca, David Menotti | 2025 | arXiv 2025 (peer-reviewed venue not confirmed) | Real (not synthetic) paired low- and high-resolution data, plus multi-frame fusion | Two SR models. Fuses OCR outputs from 5 frames, including Majority Vote by Character Position (MVCP) | **UFPR-SR-Plates**: 10,000 tracks, 100,000 paired images | Recognition went from **1.7%** (low-resolution) to **31.1%** (with SR) and **44.7%** (fusing OCR outputs of 5 SR frames) using LCDNet with MVCP | Absolute accuracy is still low in this extreme setting | [arXiv 2505.06393](https://arxiv.org/abs/2505.06393) | VERIFIED |
| P16 | MF-LPR²: Multi-Frame License Plate Image Restoration and Recognition using Optical Flow | Kihyun Na, Junseok Oh, Youngkwan Cho, Bumjin Kim, Sungmin Cho, Jinyoung Choi, Injung Kim | 2025 | arXiv 2025 | Restore dash-cam plates by aligning neighbouring frames | Optical-flow alignment, with correction of bad flow estimates using spatio-temporal consistency | New **RLPR** dataset: 200 low-quality sequences with pseudo ground truth | Beat 8 recent restoration models on PSNR, SSIM and LPIPS by large margins. Keeps the evidence in the original frames rather than inventing detail | Small dataset. Recognition numbers not in the snippet I read | [arXiv 2508.14797](https://arxiv.org/abs/2508.14797) | VERIFIED |
| P17 | HAT Super-Resolution and a PARSeq+CLIP4STR Voting Ensemble for Extreme In-the-Wild License Plate Recognition | Karthik Sivarama Krishnan, Koushik Sivarama Krishnan | 2026 | ICIP 2026 Grand Challenge (XLPSR), 2-page entry, top-8 finalist (arXiv note) | Challenge entry | HAT super-resolution, then an ensemble of **PARSeq-S** and **CLIP4STR-B** with confidence-weighted character voting that can abstain | XLPSR challenge data | 9.73 wECR on the public validation leaderboard. 1.7 s per sequence on an RTX 3090 | 2-page challenge report | [arXiv 2607.08896](https://arxiv.org/abs/2607.08896) | VERIFIED |

### Table-ready entries — transformer, language-model and VLM recognisers

| ID | Title | Authors | Year | Venue | Objective | Techniques | Dataset(s) | Main findings (verified) | Limitations | Link | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P18 | Layout-Independent License Plate Recognition via Integrated Vision and Language Models | Elham Shabaninia, Fatemeh Asadi-zeydabadi, Hossein Nezamabadi-pour | 2025 | arXiv 2025 | Learn plate syntax and format rules inside the recogniser, without hand-written rules | Modern detector. Transformer vision model with **iterative language modelling** (PARSeq-like refinement) | IR-LPR, UFPR-ALPR, AOLP | Better accuracy and robustness than recent segmentation-free methods. Search snippet: 94.60% on 889 night images (**not** confirmed from the abstract, so do not quote) | Preprint | [arXiv 2510.10533](https://arxiv.org/abs/2510.10533) | VERIFIED (night-time number UNCERTAIN) |
| P19 | Advancing Vehicle Plate Recognition: Multitasking Visual Language Models with VehiclePaliGemma | Nouar AlDahoul, Myles Joshua Toledo Tan, Raghava Reddy Tera, Hezerul Abdul Karim, Chee How Lim, Manish Kumar Mishra, Yasir Zaki | 2024 | arXiv 2024 | Read unclear plates with close-set characters using VLMs | Compares GPT-4o, Gemini 1.5, PaliGemma, Llama 3.2, Claude 3.5 Sonnet, LLaVA, VILA and moondream2. Fine-tunes **VehiclePaliGemma** | Malaysian plates under complex conditions | Accuracy figures cut off in the retrieved abstract, so none quoted | Closed models are costly and slow | [arXiv 2412.14197](https://arxiv.org/abs/2412.14197) | VERIFIED |
| P20 | Video-based Vehicle Surveillance in the Wild: License Plate, Make, and Model Recognition with Self Reflective Vision-Language Models | Pouya Parsa, Keya Li, Kara M. Kockelman, Seongjin Choi | 2025 | arXiv 2025 | VLM-based ALPR from smartphone and moving-camera video | Picks sharp frames, then prompts a VLM. Self-reflection step for make and model | Smartphone dataset from UT Austin | Top-1 accuracy **91.67%** for ALPR and 66.67% for make/model | Small campus dataset | [arXiv 2508.01387](https://arxiv.org/abs/2508.01387) | VERIFIED |
| P21 | LP-LLM: End-to-End Real-World Degraded License Plate Text Recognition via Large Multimodal Models | Haoyan Gong, Hongbin Liu | 2026 | arXiv 2026 | Read degraded plates end-to-end with a large multimodal model (LMM) | Qwen3-VL with a Character-Aware Multimodal Reasoning Module (learnable character-slot queries) and LoRA fine-tuning | Synthetic and real degraded data | States that general VLMs **lack explicit structure modelling** for plate character sequences (fixed length, fixed order), and that "restore, then recognise" pipelines are misaligned with the recognition goal | Needs a large model | [arXiv 2601.09116](https://arxiv.org/abs/2601.09116) | VERIFIED |
| P22 | BLPR: Robust License Plate Recognition under Viewpoint and Illumination Variations via Confidence-Driven VLM Fallback | Guillermo Auza Banegas, Diego Calvimontes Vera, Natalia Condori Peredo, Edwin Salcedo, Sergio Castro Sandoval | 2026 | arXiv 2026 | ALPR for an under-represented region (Bolivia) | YOLO detector pre-trained on Blender **synthetic** data. YOLO character recogniser. Rectification and illumination correction. **Gemma3-4B VLM called only when confidence is low** | First public Bolivian LPDR dataset | **89.6%** character-level accuracy on real data. Search snippet: using the VLM alone costs about 1,067–1,205 ms/plate (not confirmed from the abstract) | Character-level metric, not full-plate | [arXiv 2604.09927](https://arxiv.org/abs/2604.09927) | VERIFIED |
| P23 | Evaluating Vision-Language Models as a Zero-Shot Learning Alternative to YOLO and OCR for Nigerian License Plate Recognition | Ismail Ismail Tijjani, Ahmad Abubakar Mustapaha, Sunusi Ibrahim Muhammad, Muhammad Bashir Aliyu | 2026 | arXiv 2026 | Zero-shot VLMs as a replacement for YOLO+OCR | Gemini 2.0 Flash Exp, Qwen2.5-VL-7B, GPT-4o, Claude 4 Sonnet, Llama 3.2 Vision 90B, scored by character error rate (CER) | **88** curated Nigerian images | Gemini and Qwen clearly outperformed the other VLMs on hard images | **Very small test set (88 images)** | [arXiv 2607.02025](https://arxiv.org/abs/2607.02025) | VERIFIED |

### Table-ready entries — edge and real-time deployment

| ID | Title | Authors | Year | Venue | Objective | Techniques | Dataset(s) | Main findings (verified) | Limitations | Link | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P24 | A Multi-Stage Deep-Learning-Based Vehicle and License Plate Recognition System with Real-Time Edge Inference | Adel Ammar, Anis Koubaa, Wadii Boulila, Bilel Benjdira, Yasser Alhabashi | 2023 | Sensors (MDPI) 23(4):2120 | Real-time video ALPR plus car-model recognition on edge GPUs | Two detectors, an image classifier and a **multi-object tracker**. Uses the redundancy of Arabic and English characters on Saudi plates | Saudi plates | Real time on edge GPU devices. Search snippet: 17.1 FPS on Jetson Xavier AGX (not in the abstract I read) | Saudi-specific redundancy | [DOI 10.3390/s23042120](https://doi.org/10.3390/s23042120) | VERIFIED |
| P25 | Efficient real-time license plate recognition using deep learning on edge devices | Fedi Sonnara, Hamadi Chihaoui, Fethi Filali | 2025 | Journal of Real-Time Image Processing (Springer) | ALPR on roadside hardware under 10 W | Lightweight end-to-end network (details not read) | Not read | Abstract states the under-10 W constraint. Search snippet: under 1 GFLOP and about 25 FPS on Jetson Nano (not verified from the abstract) | — | [DOI 10.1007/s11554-025-01738-3](https://doi.org/10.1007/s11554-025-01738-3) | VERIFIED (exists; numbers UNCERTAIN) |
| P26 | Vehicle and License Plate Recognition with Novel Dataset for Toll Collection | Muhammad Usama, Hafeez Anwar, Abbas Anwar, Saeed Anwar | 2022 | arXiv 2022 | Toll ALPR in cluttered South-Asian traffic (heavy truck decorations, inconsistent plate position, mixed fonts) | YOLOv2/v3/v4 and Faster R-CNN. **Tiny YOLOv3/v4 on a Raspberry Pi** | **DVLPD**: 10k images, 6 vehicle types | mAP@0.5 of 98.8% (vehicle type), 98.5% (plate detection) and 98.3% (plate reading) | Preprint. mAP is a detection metric, not exact-string accuracy | [arXiv 2202.05631](https://arxiv.org/abs/2202.05631) | VERIFIED |
| P27 | An Embedded Real-Time License Plate Recognition System for Complex Traffic Scenes (**SL-LPR**) | Anuki Pasqual, Dulan Lokugeegana, Manimohan Thiriloganathan, Nuthya Rathnayake, Kithsiri Samarasinghe, Udaya S. K. P. Miriya Thanthrige | 2026 | arXiv 2026 | Low-cost embedded ALPR for **developing-country** traffic (Sri Lanka, similar to India) | Lightweight CNNs. Low-bitwidth quantisation (Brevitas). FPGA via FINN on Xilinx Kria KV260 | **SL-LPR** dataset of Sri Lankan road images | Detection 93.6% mAP. Character recognition 87.88%. **11.5 FPS** end-to-end on the KV260 | FPGA toolchain is beyond a typical B.Tech project | [arXiv 2606.27772](https://arxiv.org/abs/2606.27772) | VERIFIED |
| P28 | Real-time Bangla License Plate Recognition System for Low Resource Video-based Applications | Alif Ashrafee, Akib Mohammed Khan, Mohammad Sabik Irbaz, MD Abdullah Al Nasim | 2021 | WACV 2022 Real-World Surveillance workshop (arXiv note) | Low-resource real-time video ALPR | Haar-cascade filter on a MobileNet-SSDv2 detector. Temporal frame separation. Google Vision API for OCR | New Bangla image and video datasets | AP(0.5) 86%. On video: 82.7% detection rate, **60.8% OCR F1**, 27.2 FPS | OCR depends on a cloud API | [arXiv 2108.08339](https://arxiv.org/abs/2108.08339) | VERIFIED |

### Cited Findings
- Leave-one-dataset-out testing causes "significant drops in performance for most datasets" across 12 OCR models and 9 datasets — [arXiv 2201.00267](https://arxiv.org/abs/2201.00267)
- A lightweight classifier identifies a plate's source dataset with more than 95% accuracy, which points to dataset bias — [arXiv 2208.10657](https://arxiv.org/abs/2208.10657)
- Near-duplicates in train/test splits "significantly biased" LPR evaluation. Model rankings changed under fair splits — [arXiv 2304.04653](https://arxiv.org/abs/2304.04653)
- Fusing 4–6 models gives the best speed/accuracy trade-off — [arXiv 2309.04331](https://arxiv.org/abs/2309.04331)
- Multi-frame fusion of super-resolved images raised recognition from 31.1% (single SR image) to 44.7% (5 frames, MVCP) on real low-resolution data — [arXiv 2505.06393](https://arxiv.org/abs/2505.06393)
- General VLMs lack explicit structure modelling for plate sequences — [arXiv 2601.09116](https://arxiv.org/abs/2601.09116)
- Calling a lightweight VLM only on low-confidence plates gave 89.6% character accuracy on Bolivian plates — [arXiv 2604.09927](https://arxiv.org/abs/2604.09927)
- A zero-shot VLM study on Nigerian plates used only 88 images — [arXiv 2607.02025](https://arxiv.org/abs/2607.02025)
- An embedded developing-country ALPR ran at 11.5 FPS on an FPGA after quantisation — [arXiv 2606.27772](https://arxiv.org/abs/2606.27772)
- Tiny YOLO variants were tested on a Raspberry Pi for toll ALPR — [arXiv 2202.05631](https://arxiv.org/abs/2202.05631)

### Inferences
- **For the team's report:** any accuracy the team claims should come from a **duplicate-free, ideally cross-dataset** split (P8–P10). This is cheap to do and is real methodological rigour.
- Combining frames from a tracked vehicle (P15, P16, P11) is a simple and well-supported way to improve accuracy. Character-position majority voting needs no extra model training.
- VLMs are a credible **fallback or labelling aid** rather than the main OCR, given their latency, hallucination risk (P21, P22) and small evaluation sets (P23). A VLM-as-fallback with confidence gating (P22) is a feasible experiment.
- PARSeq-style recognisers (P17, P18) learn plate syntax implicitly. Comparing them with CRNN plus explicit Indian-syntax decoding is a clean ablation (an experiment that adds or removes one component to measure its effect).

### Gaps
- I did not open the full texts of P13 (journal venue), P19 (accuracies), P25 (numbers) or P18 (night-time numbers). Those numbers should not be quoted unless someone checks the PDFs.
- I found no verified peer-reviewed paper specifically on **night or low-light Indian** ALPR. The low-light items I found were general traffic-image enhancement (for example arXiv 2511.17612, not verified) and are not included.
- I did not verify a Papers-With-Code-style leaderboard. That service has been discontinued or changed, and I did not check its successors.

---

## Q3. Indian-specific ALPR papers and datasets

### Takeaway
Indian ALPR research is **thin and mostly low-rigour**. The two most useful verified items are:
- **Tanwar et al. 2021** — an open dataset: 16,192 images and 21,683 plates, with plate and character 4-point annotations.
- **Nadiminti et al. 2022** — shows that a CCPD-trained architecture **does not transfer directly** to Indian plates.

Peer-reviewed Indian-data papers mostly use YOLOv5 with Tesseract or an LSTM-based OCR, and report mAP or loosely defined accuracy rather than exact-plate accuracy on fair splits. I found **no verified peer-reviewed paper that focuses on Indian two-line plates**.

### Table-ready entries

| ID | Title | Authors | Year | Venue | Objective | Techniques | Dataset(s) | Main findings (verified) | Limitations | Link | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P29 | Indian Licence Plate Dataset in the wild | Sanchit Tanwar, Ayush Tiwari, Ritesh Chowdhry | 2021 | arXiv 2021 (5-page preprint) | Open Indian plate dataset plus benchmark | Two stages: plate localisation (object detection versus semantic segmentation), then **LPRNet**-based OCR | **16,192 images, 21,683 plates**, 4-point annotation for each plate **and each character** | Says models trained on Chinese or Brazilian datasets do not perform well on Indian plates because fonts and designs differ. Provides benchmarks | Preprint. Download availability and licence not checked | [arXiv 2111.06054](https://arxiv.org/abs/2111.06054) | VERIFIED |
| P30 | Exploration of an End-to-End Automatic Number-plate Recognition neural network for Indian datasets | Sai Sirisha Nadiminti, Pranav Kant Gaur, Abhilash Bhardwaj | 2022 | arXiv 2022 | Test whether the CCPD end-to-end architecture transfers to India | Adapts the CCPD E2E network | Releases an "expanding" Indian dataset, currently **1.5k images**, with a documented procedure for growing it | CCPD's model **could not be reused directly** because Indian plates vary in size, font, script and shape. Aligning the Indian data's characteristics with CCPD improved plate detection by **42.86%** | Small dataset | [arXiv 2207.06657](https://arxiv.org/abs/2207.06657) | VERIFIED |
| P31 | A Novel Memory and Time-Efficient ALPR System Based on YOLOv5 | Piyush Batra, Imran Hussain, Mohd Abdul Ahad, Gabriella Casalino, Mohammad Afshar Alam, Aqeel Khalique, Syed Imtiyaz Hassan | 2022 | Sensors (MDPI) 22(14):5283 | Lightweight ALPR for IoT devices | Transfer-learned YOLOv5 detector, **LSTM-based OCR engine** (Tesseract-style), compared with YOLOv4 | Google Open Images plus an "Indian License plate dataset" | 14 MB model. **87.2% mAP** detection. 4.8 ms detection on an Nvidia T4. About **85 ms** end to end | Reports a detection metric, not exact-plate accuracy on a fair split | [DOI 10.3390/s22145283](https://doi.org/10.3390/s22145283) | VERIFIED |
| P32 | Automatic Number Plate Recognition System for Indian Number Plates using Machine Learning Techniques | Gayatri Hajare, Utkarsh Kharche, Pritam Mahajan, Apurva Shinde | 2022 | ITM Web of Conferences 44 (ICACC 2022) | Indian ANPR, a typical student-level system | **YOLOv5 detection, Tesseract OCR** | Not read | Abstract notes plates vary between states in language, size, spacing and font. Search snippet: **79.84%** recognition (not verified from the abstract) | Off-the-shelf Tesseract | [DOI 10.1051/itmconf/20224403044](https://doi.org/10.1051/itmconf/20224403044) | VERIFIED (exists; 79.84% UNCERTAIN) |
| U1 | A Deep Learning-Based Indian License Plate Recognition Framework to Enhance Intelligent Transportation Systems | Not checked | Not checked | IEEE (document 11725899) | — | Snippet: Haar cascade, OpenCV segmentation, CNN | — | Snippet: 97.46% character accuracy | — | [IEEE Xplore 11725899](https://ieeexplore.ieee.org/abstract/document/11725899/) | **UNCERTAIN** (snippet only) |
| U2 | Real-Time Indian License Plate Recognition Using AI-Based Detection-by-Tracking | Koduru Swathi Sree, Nelakuditi Usha Rani | Snippet: Dec 2025 | SSRN preprint | — | Snippet: YOLOv8 + EasyOCR + tracking | Snippet: more than 4,000 Indian images | Snippet: 95% detection, 94% recognition | Not peer-reviewed | [SSRN 5909042](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5909042) | **UNCERTAIN** (snippet only) |
| U3 | IEEE DataPort datasets: "VisionPlate ANPR: Indian Vehicle Classification, License Plate Detection, and OCR Dataset" and "Indian License Plate Recognition Dataset (YOLO & OCR)" | Not checked | Not checked | IEEE DataPort | Indian datasets | — | — | Possibly behind a subscription | — | [VisionPlate](https://ieee-dataport.org/documents/visionplate-anpr-indian-vehicle-classification-license-plate-detection-and-ocr-dataset) · [YOLO & OCR](https://ieee-dataport.org/documents/indian-license-plate-recognition-dataset-yolo-ocr) | **UNCERTAIN** |

### Cited Findings
- No large open-source Indian dataset existed. Models trained on Chinese or Brazilian data do not perform well on Indian plates because of different fonts and designs — [arXiv 2111.06054](https://arxiv.org/abs/2111.06054)
- Indian plates vary widely in size, font, script and shape, and "a comprehensive dataset of Indian scenario is missing". The CCPD model could not be reused directly — [arXiv 2207.06657](https://arxiv.org/abs/2207.06657)
- Indian plates differ between states in language, size, letter spacing and font, and owners customise plates — [DOI 10.1051/itmconf/20224403044](https://doi.org/10.1051/itmconf/20224403044)
- A YOLOv5 + LSTM-OCR system on Indian data reported 87.2% mAP, a 14 MB model and about 85 ms end to end — [DOI 10.3390/s22145283](https://doi.org/10.3390/s22145283)
- Neighbouring South-Asian contexts (Pakistan toll plazas, Sri Lanka, Bangladesh) report cluttered plates, decorations and inconsistent plate placement. Each built its own dataset — [arXiv 2202.05631](https://arxiv.org/abs/2202.05631); [arXiv 2606.27772](https://arxiv.org/abs/2606.27772); [arXiv 2108.08339](https://arxiv.org/abs/2108.08339)
- Several public GitHub projects for Indian ANPR handle two-row plates by splitting or rearranging the rows, or with position-based correction of look-alike characters (O/0, B/8). One project's README says it fails on two-row plates. These are **unreviewed code, not literature** — e.g. [sush1393/Indian-License-Plate-Recognition](https://github.com/sush1393/Indian-License-Plate-Recognition), [DushyantRajpurohit/indian-anpr](https://github.com/DushyantRajpurohit/indian-anpr)

### Inferences
- An Indian benchmark with **exact-string labels, one-line/two-line flags, fair (duplicate-free) splits and a cross-dataset test** would be more rigorous than most published Indian ANPR papers. A student team could realistically build it at modest scale (a few thousand plates).
- The Indian peer-reviewed baseline (YOLOv5 + Tesseract or LSTM) is weak enough that a well-evaluated CRNN or PARSeq with syntax-aware decoding should show a measurable improvement.

### Gaps
- IEEE Xplore, Springer and ScienceDirect could not be searched in depth with my tools. Some peer-reviewed Indian ALPR journal papers (2023–2026) may exist that I did not find. **Recommended:** a manual Google Scholar or IEEE Xplore search for "Indian license plate" plus "two-line" or "double-row".
- The licences and download availability of the Tanwar (P29) and Nadiminti (P30) datasets were not checked.
- I found no verified Indian paper on HSRP (High Security Registration Plate) specific recognition, or on recognising non-Latin scripts on Indian plates.

---

## Q4. Surveys to anchor the literature-review chapter

### Takeaway
Two verified 2021 surveys (IEEE Access, and Sensors from MDPI) give the problem framing. Both point to illumination, weather, non-standard formats and hardware limits as open problems. Neither covers the post-2022 work on evaluation bias or VLMs, so the team's review should go beyond them.

### Table-ready entries

| ID | Title | Authors | Year | Venue | Objective | Main points (verified from abstract) | Link | Status |
|---|---|---|---|---|---|---|---|---|
| S1 | Automated License Plate Recognition: A Survey on Methods and Techniques | Jithmi Shashirangana, Heshan Padmasiri, Dulani Meedeniya, Charith Perera | 2021 | IEEE Access | Critical review of ALPR methods | Many approaches are sensitive to illumination changes and "operate mostly in daylight". Covers deployment from handheld devices to cloud. Lists open challenges and future directions for extreme conditions. 296 citations (OpenAlex) | [DOI 10.1109/ACCESS.2020.3047929](https://doi.org/10.1109/ACCESS.2020.3047929) | VERIFIED |
| S2 | Automatic Number Plate Recognition: A Detailed Survey of Relevant Algorithms | Lubna, Naveed Mufti, Syed Afaq Ali Shah | 2021 | Sensors 21(9):3028 | Survey and performance comparison of ANPR algorithms | Lists failure factors: plate condition, **non-standardised formats**, complex scenes, camera quality and mounting, distortion, motion blur, contrast, reflections, processing/memory limits, day/night, indoor/outdoor | [DOI 10.3390/s21093028](https://doi.org/10.3390/s21093028) | VERIFIED |
| S3 | A Review Paper on Automatic Number Plate Recognition using Machine Learning … Opportunities and Limitations | Rajat Kumar Prajapati, Yatharth Bhardwaj, Ritesh Kumar Jain, Kamal Kant Hiran | 2023 | IEEE CICTN 2023 | Indian-authored review | Contents not read | [DOI 10.1109/CICTN57981.2023.10141318](https://doi.org/10.1109/CICTN57981.2023.10141318) | VERIFIED (exists; contents not read) |

### Cited Findings
- ALPR approaches are often sensitive to illumination and work mostly in daylight — [OpenAlex abstract of Shashirangana et al.](https://api.openalex.org/works/doi:10.1109/ACCESS.2020.3047929)
- Non-standard formats, motion blur, reflections and processing/memory limits all reduce ANPR performance — [Lubna et al., Sensors 2021](https://doi.org/10.3390/s21093028)

### Inferences
- Use S1 and S2 for the background and taxonomy chapter. Use P8–P10 to show that the field's evaluation practice has changed since those surveys.

### Gaps
- No verified post-2023 comprehensive ALPR survey was found in this pass.

---

## Q5. Research gaps, and which ones a 5-student team can realistically address in 6–9 months

### Takeaway
The most feasible high-value contributions are:
- an **Indian benchmark with fair, duplicate-free splits and exact-string labels** (including a one-line/two-line flag), evaluated cross-dataset;
- **Indian-syntax-aware decoding or correction** on top of CRNN or PARSeq;
- **multi-frame (track-level) voting**;
- an optional **confidence-gated fallback** (to a VLM or to a human reviewer).

Each rests on published evidence (P8–P11, P15, P18, P22) and can be measured with exact-plate accuracy and CER on a single consumer GPU or CPU.

### Gap-by-gap analysis

| Gap | Evidence it is a gap | Feasibility (5 students, 6–9 months) | Suggested measurable experiment |
|---|---|---|---|
| **G1. Indian two-line (stacked) plates** | Multi-line LPR exists (P7, ICPR 2018), but no verified Indian two-line paper was found. Public Indian repos treat it ad hoc or fail on it | **High** | Compare (a) splitting the rows and joining them, (b) a layout classifier with per-layout recognisers (as in P3), and (c) a 2D-attention recogniser such as PARSeq (P17, P18). Report exact-match accuracy separately for one-line and two-line plates |
| **G2. Heterogeneous fonts and non-standard plates** | P29, P30, P32 and S2 all name font and format diversity | Medium | Report an error breakdown by plate type (HSRP versus older plates, commercial yellow versus private white). Add synthetic font augmentation (as in P22's synthetic pre-training) |
| **G3. No public Indian benchmark with text labels and fair splits** | P29 and P30 say Indian data is scarce. P10 shows near-duplicates inflate results | **High** (labelling effort) | Build a dataset of a few thousand images with exact strings, layout flags, vehicle/track IDs and **plate-level de-duplication** across splits. Publish the split protocol |
| **G4. Near-duplicate leakage** | P10: substantial accuracy drops and reordered model rankings | **High** (cheap) | Report accuracy for both a random split and a plate-ID-disjoint split on the team's data and on P29. The size of the gap is itself a finding |
| **G5. Cross-dataset generalisation** | P8, P9 | **High** | Train on one Indian source and test on another (for example own data versus P29 or P30), and the reverse. Optionally pre-train on CCPD or UFPR, then fine-tune |
| **G6. Syntax-aware decoding for Indian formats** | P3 uses layout rules. P18 learns syntax implicitly. P21 says VLMs lack structure modelling | **High** | Compare raw CTC greedy decoding, regex/position-constrained decoding (state code, district digits, series letters, 4 digits, BH series) and PARSeq's built-in language model. Measure CER and exact-match |
| **G7. Multi-frame / track-level fusion** | P15 (31.1% → 44.7%), P16, P11, P24 | **High** with a tracker (ByteTrack/DeepSORT) | Compare single best frame, highest-confidence frame and character-position majority vote over N frames. Measure accuracy against N and against latency |
| **G8. Low-light / night** | S1 says methods "operate mostly in daylight". No verified Indian night study found | Medium (needs night capture) | Collect a night subset. Compare CLAHE/gamma correction, a learned low-light enhancer and no enhancement, measured by OCR accuracy (not PSNR) |
| **G9. Low-resource CPU / edge deployment** | P5 (CPU speed), P24–P28 | Medium–High | Export to ONNX/OpenVINO with INT8 quantisation. Report FPS and accuracy loss on a laptop CPU or a Raspberry Pi 5. Avoid FPGA (P27) as too specialised |
| **G10. Human-in-the-loop correction** | P22 (fallback on low confidence) and P17 (abstaining) show confidence gating works. No verified paper measured human correction effort | **High** | Set a confidence threshold that sends plates to a dashboard review queue. Report a coverage-versus-accuracy curve and human corrections per 100 vehicles. Feed corrections back into fine-tuning (active learning) |
| **G11. VLM as fallback or labeller** | P19–P23. Latency and hallucination noted (P21, P22) | Medium (API cost or a local 4–7B model) | Use a VLM only for low-confidence crops, or to pre-label data for human checking. Measure the accuracy gain against latency and cost |
| **G12. Privacy-preserving ANPR** | No verified ALPR privacy paper found in this pass (gap in **my** search, not proof of absence) | Medium (engineering) | Retention limits, hashing plate numbers for non-watchlist matching, role-based access, audit logs, face/background blurring of stored images. Mostly a system-design contribution |

### Cited Findings (supporting the gap table)
- Fair splits reduce accuracy and change model rankings — [arXiv 2304.04653](https://arxiv.org/abs/2304.04653)
- Cross-dataset performance drops for most datasets — [arXiv 2201.00267](https://arxiv.org/abs/2201.00267)
- Multi-frame majority vote by character position improves recognition on real low-resolution data — [arXiv 2505.06393](https://arxiv.org/abs/2505.06393)
- Layout classification plus post-processing rules improve recognition across regions — [DOI 10.1049/itr2.12030](https://doi.org/10.1049/itr2.12030)
- A transformer recogniser with iterative language modelling learns plate format rules without hand-written heuristics — [arXiv 2510.10533](https://arxiv.org/abs/2510.10533)
- A confidence-triggered VLM fallback is a working design pattern — [arXiv 2604.09927](https://arxiv.org/abs/2604.09927)
- Indian data scarcity and failure to transfer from foreign datasets — [arXiv 2111.06054](https://arxiv.org/abs/2111.06054); [arXiv 2207.06657](https://arxiv.org/abs/2207.06657)

### Inferences (recommendations, not established facts)
- **Recommended core contribution:** "A fairly evaluated Indian ANPR pipeline that handles two-line plates, using syntax-aware decoding and track-level voting, with a human-in-the-loop dashboard." Evaluate it with plate-disjoint splits and at least one cross-dataset test. This covers G1, G3–G7 and G10, needs no large compute, and has a clear ablation table:
  1. baseline;
  2. plus layout handling;
  3. plus syntax decoding;
  4. plus multi-frame voting;
  5. plus confidence-gated review.
- **Stretch goals:** CPU/edge INT8 deployment (G9); night subset (G8); VLM fallback (G11).
- **Avoid as the main contribution:** training super-resolution GANs (P14, P16) or FPGA deployment (P27). These are research-group-scale efforts.

### Gaps
- I could not confirm whether any 2024–2026 peer-reviewed paper already publishes an Indian two-line benchmark with fair splits. The team should run a final Google Scholar check before claiming novelty.
- I found no verified privacy-preserving ALPR paper in this pass. A dedicated search is needed before writing that section.
- The team should verify the exact Indian registration formats (including the BH series and HSRP rules) from MoRTH / CMVR sources. That was outside this literature pass.
