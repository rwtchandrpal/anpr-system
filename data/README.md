# data/

Local datasets live here and are **never committed** (plate images are personal data).

Suggested layout:

```
data/
  raw/          # gate photos and videos as captured (EXIF/GPS stripped)
  public/       # downloaded public datasets, each in its own folder with its licence
  labelled/     # exported labels from CVAT / Label Studio
  splits/       # plate-disjoint train/val/test lists
  test_locked/  # locked test set from separate days; never used for training
```

## Label format (proposal, to agree in MVP-51)

`labels.csv`, UTF-8, one row per plate (an image with no plate gets one row with an empty
plate and box). Image paths are relative to the CSV's folder.

```
image,plate,x1,y1,x2,y2,layout,conditions,source,capture_day,group
gate/2027-01-10/0001.jpg,MH12AB1234,412,610,588,660,one_row,blur;angle,gate,2027-01-10,
```

| Column | Meaning |
|---|---|
| `plate` | Exact text, A-Z and 0-9 only (two-row plates: top row then bottom). Empty if a person cannot read it |
| `x1,y1,x2,y2` | Plate box in pixels |
| `layout` | `one_row` or `two_row` |
| `conditions` | `;`-separated tags, e.g. `blur;angle;dirt;night` |
| `source` | `gate`, `phone` or the public dataset's name |
| `capture_day` | `YYYY-MM-DD` (the test set uses separate days) |
| `layout` empty | Not labelled yet; read as `unknown` |
| `group` | Optional. Images with the same group always go to the same split (e.g. augmented copies of one photo) |

Tools: `eval/split.py` (plate-disjoint splits, locked test set) and `eval/run.py`
(evaluation). See `eval/README.md`.

## Candidate public datasets (MVP-53)

Found by a web search on 2026-12-20. **Nothing here is downloaded yet.** Before you download a
dataset, open its page, check the licence again, and move it to the "In use" table below.

Licence key: **OK** = CC BY or CC0, fine for an AGPL project with attribution. **Team decision**
= non-commercial (NC) or no-derivatives (ND); maybe fine for a college project, but the team must
agree first (it affects the model weights we publish in PIL-14). **No** = we cannot use it.

| Dataset | Images | Plate text? | Two-row? | Labels | Licence | Access | Use for |
|---|---|---|---|---|---|---|---|
| [Number Plate Number Identification (Bapatla Engg. College, Zenodo)](https://zenodo.org/records/13954136) | 1,700 | Yes (Excel: image, plate) | Not stated | No boxes | CC BY 4.0 (**OK**) | Free, 1.5 GB zip | OCR text. **Downloaded**, see "In use" |
| [NPDS, IURS (Mendeley)](https://data.mendeley.com/datasets/sxrnr7hwtk/1) | 19,309 files from ~4,000 original photos | No | Not stated | COCO boxes | CC BY 4.0 (**OK**) | Free | Detector. **Downloaded**, see "In use" |
| [ANPRINR character set, IURS (Mendeley)](https://data.mendeley.com/datasets/znghtgfnnf/1) | 8,168 | Characters only | Not stated | COCO character boxes | CC BY 4.0 (**OK**) | Free | Limited: our OCR reads whole plates |
| [Indian Truck License Plates sample (witvix)](https://github.com/witvix/indian-truck-license-plates) | 470 (589 plates) | Yes | Yes (69% two-line) | YOLO, COCO, CSV | CC BY-NC 4.0 (**Team decision**) | Free (Kaggle login or HF form) | OCR on two-row plates; trucks only |
| [DataCluster Labs sample (Hugging Face)](https://huggingface.co/datasets/Dataclusterlabspvtltd/indian-number-plates-dataset) | ~200 | Yes | Not stated | Pascal VOC + text | CC BY-NC-ND 4.0; card forbids training models (**No**) | Free | Don't use |
| [Indian LPR dataset (IEEE DataPort)](https://ieee-dataport.org/documents/indian-license-plate-recognition-dataset-yolo-ocr) | Not shown | Characters only | "Multi-line" mentioned | YOLO + character folders | CC BY 4.0 (**OK**) | Paid IEEE subscription | Only if the college has a subscription |
| [IND-VNP (IEEE DataPort)](https://ieee-dataport.org/documents/ind-vnp-indian-vehicle-and-number-plate-image-dataset) | Not checked | Not checked | Not checked | Not checked | CC BY-NC-SA 4.0 per search result, not checked (**Team decision**) | IEEE login | Check the page first |
| [Indian Licence Plate Dataset in the wild (Tanwar et al.)](https://github.com/sanchit2843/Indian_LPR) | 16,192 (21,683 plates) | Yes | Yes | 4-point boxes | Not public | Not available | Cite in the report only |
| Roboflow Universe projects (search "Indian license plate") | 50 to ~1,000 each | Usually no | Varies | YOLO / COCO | Several show CC BY 4.0 in search results, not checked | Free (Roboflow login) | Detector. Check each page; many copy each other, so remove duplicates |

Notes:

- Most open sets have **boxes only**. Indian plate **text**, and two-row plates in particular,
  is rare in open data. Our own gate photos (MVP-54) and synthetic plates (STR-04) matter most for OCR.
- Public data never goes into `test_locked/`; the locked test set is our own gate photos only.
- Keep the `source` column in `labels.csv` set to the dataset's name so results can be split by source.

## In use

Convert everything in this table into one labels file (ACC-02):

```powershell
python eval/convert_public.py --public-dir data/public --out data/public/labels.csv
```

On 2026-12-20 this wrote 22,050 rows for 20,760 images: 1,451 Bapatla images with plate text
(15 tagged `text_unverified`) and 19,309 NPDS images with boxes (3,354 groups).

| Dataset | Folder | Licence | Downloaded on | Attribution |
|---|---|---|---|---|
| NPDS v1, IURS ([Mendeley](https://data.mendeley.com/datasets/sxrnr7hwtk/1), DOI 10.17632/sxrnr7hwtk.1; Roboflow export of [NPDS-v2](https://universe.roboflow.com/number-plate-gfzbb/npds-xzkhu)) | `public/mendeley_npds_sxrnr7hwtk/raw/` | CC BY 4.0 | 2026-12-20 (inner zip SHA-256 `ae6f99cf...b240fca`, matches Mendeley) | Credit the IURS NPDS dataset and its DOI in the report |
| Number Plate Number Identification, Bapatla Engineering College ([Zenodo record 13954136](https://zenodo.org/records/13954136), v1, 2024-10-19) | `public/zenodo_bapatla_13954136/raw/` | CC BY 4.0 | 2026-12-20 (zip MD5 `e0a3d1e1...b86149`, matches Zenodo) | Credit Bapatla Engineering College and the Zenodo record in the report |

**NPDS warnings** (checked 2026-12-20):

- Every photo was resized to 640x640 (stretched) and augmented into several copies with random
  horizontal **and vertical** flips, 90-degree rotations, shear and noise. Upside-down and mirrored
  plates never happen at our gate; consider dropping those copies or keeping one copy per photo.
- The 19,309 files come from about 4,000 original photos. The original name is the part of the file
  name before `.rf.<hash>.jpg`.
- **Its own train/valid/test split leaks**: 599 test photos and 1,096 valid photos also appear in
  train as augmented copies. Ignore that split. Re-split by original photo, and never use it for
  `test_locked/`.
- Labels are plate boxes only (one class, `Number-Plate`); no plate text.
- Some photos with two vehicles have a box on only one plate. Expect some "false positives"
  that are really unlabelled plates when you evaluate a detector on it.
- The converter tags every NPDS row `greyscale;stretched`, adds `augmented` for `train/`, and
  sets `group` to the original photo name. Some file names are shared by 2 or 3 different photos;
  those are grouped together, which is safe (it only makes groups bigger).

**Zenodo (Bapatla) warnings** (checked 2026-12-20):

- `number_plate.xlsx` has columns `Image` and `GroundTruthNumber`; no boxes. Three groups of files:
  - 596 PNGs named by state code (`AP1.png`, `DL12.png`, ...): plates from 35 states and UTs.
  - 858 JPGs `y (N).jpg`: mostly Andhra Pradesh plates (the Bapatla photos).
  - 246 PNGs `C (N).png`: **187 of these are not Indian plates** (UK-style and other formats). Leave
    this group out.
- File names in the sheet don't match the files: `C1.png` is `C (1).png`, and `Y1.png` is
  `y (1).jpg`. Match on the name without the extension.
- 5 rows still don't match a file (`C270`, `C407`, `DL36`, `WB55`, `Y859`), and 5 files have no row.
  Probably typos; check by eye or drop them. Don't guess.
- 24 `y` labels don't fit our standard format (for example `AP39H807`, `P07BJ0544`). Some are old
  plates with fewer than 4 digits, some look like typos. Check them against the image before use.
- Some plates appear several times (up to 6 photos of one plate), so split by plate, not by image.
