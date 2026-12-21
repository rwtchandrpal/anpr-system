<div align="right">Chapter 6</div>

---

<div align="center">

# CONCLUSION

</div>

## 6.1 Conclusion

This project developed a Gate Vehicle Entry System that reads the number plate of a vehicle at the campus gate, checks it against the college's registered vehicles and advises the guard to Allow or Check. It covers the whole gate process: recognition from a photograph, video or live camera; a safe decision rule; a live guard screen with a quick visitor form; an audited record of every entry; and an administrator dashboard.

The objectives set in Chapter 3 that concern the application have been achieved. The recognition pipeline reads standard and BH-series Indian plates on a CPU laptop at 24.8 to 36.9 processed frames per second, far above the target of 5. The decision gives Allow only for an exact, confident, format-valid match with an active registered vehicle, and every other case, including system errors, gives Check; this behaviour is verified by an automated suite of 350 passing tests. Each vehicle passage produces exactly one entry that preserves the raw OCR output, all corrections and the model version. Personal data is protected by server-side role checks, an audit log, limited image retention, HTTPS and fully offline operation. The tools for the seventh objective, a fair accuracy evaluation with plate-disjoint splits and a locked test set, are complete. The pretrained baseline on public Indian data reaches detection recall 0.807 and end-to-end exact match 0.367 with grammar; two-row plates (0.174) are the main weakness, and fine-tuning on the college's own gate photographs is needed before a pilot.

The design is maintainable: the recognition package is shared with the evaluation scripts, models are swapped through a manifest, the decision lives in one tested function, and continuous integration checks every change. For the College of Technology, the system is a low-cost, privacy-respecting replacement for the paper register, built from open-source software and ordinary hardware.

## 6.2 Future Scope

1. **Fine-tune the models on Indian plates.** Label the collected gate images and public datasets, fine-tune the detector and OCR candidates (fast-plate-ocr and PaddleOCR recognition), choose the better OCR model, and calibrate the confidence threshold on a coverage-versus-accuracy curve so that wrong Allows stay near zero.
2. **Complete the evaluation and gate pilot.** Report baseline and fine-tuned accuracy on the locked test set, per-frame versus per-vehicle accuracy on recorded gate video, and run a pilot with the guards to measure real wrong-Allow rates, entries per passage and visitor entry time, and to collect their feedback.
3. **Improve two-row and angled plates.** Add perspective rectification of plate crops and, if needed, a layout classifier that splits two-row plates before OCR; report two-row plates as a separate slice.
4. **Learn from corrections.** Export the guard and admin plate corrections, which are already stored as labelled samples, and use them for an active-learning round of OCR retraining; add a synthetic Indian plate generator for extra training data.
5. **Extend coverage.** Record bikes as entries without alerts, test at night under the gate lights, and support more than one camera and exit-gate logging.
6. **Edge and hardware options.** Test the pipeline on a low-power edge device (such as a Raspberry Pi 5 with an accelerator or a Jetson board), and add PDF export of reports if the college requires it.
