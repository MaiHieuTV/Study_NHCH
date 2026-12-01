# StudyHub v3 — implementation notes

- Source files belong in `subjects/<slug>/sources/`.
- Supported question sources: PDF, DOCX, TXT, MD, JSON, CSV, XLSX.
- GitHub Actions runs parsing, answer lookup, and rebuild.
- Each subject gets `missing-answers.json` containing only unanswered questions.
- `assets/parse-errors.json` records parser errors and duplicate question detection.
- Manual answers are stored in `answers/manual-answers.json`.
- Optional answer sounds: `assets/audio/correct.mp3` and `assets/audio/wrong.mp3`.
- The Admin page can upload source files and push manual answers through the GitHub Contents API.
