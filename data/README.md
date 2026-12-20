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
image,plate,x1,y1,x2,y2,layout,conditions,source,capture_day
gate/2027-01-10/0001.jpg,MH12AB1234,412,610,588,660,one_row,blur;angle,gate,2027-01-10
```

| Column | Meaning |
|---|---|
| `plate` | Exact text, A-Z and 0-9 only (two-row plates: top row then bottom). Empty if a person cannot read it |
| `x1,y1,x2,y2` | Plate box in pixels |
| `layout` | `one_row` or `two_row` |
| `conditions` | `;`-separated tags, e.g. `blur;angle;dirt;night` |
| `source` | `gate`, `phone` or the public dataset's name |
| `capture_day` | `YYYY-MM-DD` (the test set uses separate days) |

Tools: `eval/split.py` (plate-disjoint splits, locked test set) and `eval/run.py`
(evaluation). See `eval/README.md`.
