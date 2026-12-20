# Project presentation

- `Project_Presentation.pptx`: the 42-slide proposal deck, in four PowerPoint sections (10, 11, 11 and 10 slides)
  (one per presenter). Speaker notes are in each slide's notes.
- `Presentation_Notes.md`: slide titles, speaker notes and references, generated with the deck.
- `assets/`: pictures used on the slides. The pipeline pictures come from the real models run on a
  synthetic test image (no real vehicle); the diagrams are trimmed copies of `docs/report/figures/`.

## Rebuild

From the repo root, with the project venv and the models in `models/`:

```powershell
.venv\Scripts\python.exe docs/presentation/build/make_visuals.py
cd docs/presentation/build; npm install; node build_deck.js
```

Edit slide text and notes in `build/build_deck.js`, not in the `.pptx`, or the next build overwrites them.
