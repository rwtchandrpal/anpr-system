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
