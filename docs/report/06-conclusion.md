<div align="right">Chapter 6</div>

---

<div align="center">

# CONCLUSION

</div>

## 6.1 Conclusion

This project developed a Gate Vehicle Entry System that reads the number plate of a vehicle at the campus gate, checks it against the list of vehicles registered by the college and advises the guard to Allow or Check. The completed system covers the whole gate process: recognition from a photograph, recorded video or live camera; a safe decision rule; a live guard screen with alerts and a quick visitor form; a searchable, audited record of every entry; and an administrator dashboard with vehicle management, import, search, reports, users and settings.

The objectives set in Chapter 3 that concern the application have been achieved. The recognition pipeline reads standard and BH-series Indian plates on a CPU laptop at 24.8 to 36.9 processed frames per second, far above the target of 5. The decision gives Allow only for an exact, confident, format-valid match with an active registered vehicle, and every other case, including system errors, gives Check; this behaviour is verified by an automated suite of 350 passing tests. Each vehicle passage produces exactly one entry that preserves the raw OCR output, all corrections and the model version. Personal data is protected by server-side role checks, an audit log, limited image retention, HTTPS and fully offline operation. The tools for the seventh objective, a fair accuracy evaluation with plate-disjoint splits and a locked test set, are complete. *[PLACEHOLDER: state the measured baseline and fine-tuned accuracy and the pilot outcome.]*

The architecture is designed to be maintained. The recognition package is shared by the application and the evaluation scripts, so reported accuracy always describes the code that runs at the gate. The detector and OCR model sit behind interfaces and a manifest, so improved models can be installed without code changes. The decision lives in one tested function, database changes are versioned migrations, and continuous integration runs lint, tests and dependency audits on every change. For the College of Technology, the system offers a low-cost, privacy-respecting replacement for the paper register, built entirely from open-source software and ordinary hardware.

## 6.2 Future Scope

1. **Fine-tune the models on Indian plates.** Label the collected gate images and public datasets, fine-tune the detector and OCR candidates (fast-plate-ocr and PaddleOCR recognition), choose the better OCR model, and calibrate the confidence threshold on a coverage-versus-accuracy curve so that wrong Allows stay near zero.
2. **Complete the evaluation and gate pilot.** Report baseline and fine-tuned accuracy on the locked test set, per-frame versus per-vehicle accuracy on recorded gate video, and run a pilot with the guards to measure real wrong-Allow rates, entries per passage and visitor entry time, and to collect their feedback.
3. **Improve two-row and angled plates.** Add perspective rectification of plate crops and, if needed, a layout classifier that splits two-row plates before OCR; report two-row plates as a separate slice.
4. **Learn from corrections.** Export the guard and admin plate corrections, which are already stored as labelled samples, and use them for an active-learning round of OCR retraining; add a synthetic Indian plate generator for extra training data.
5. **Extend coverage.** Record bikes as entries without alerts, test at night under the gate lights, and support more than one camera and exit-gate logging.
6. **Edge and hardware options.** Test the pipeline on a low-power edge device (such as a Raspberry Pi 5 with an accelerator or a Jetson board), and add PDF export of reports if the college requires it.
