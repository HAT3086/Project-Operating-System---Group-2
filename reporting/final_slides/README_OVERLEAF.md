# Overleaf Setup & Post-Freeze Checklist (`reporting/final_slides/`)

This folder is **self-contained** and compiles directly on Overleaf using **`pdfLaTeX`**.

## Files to Upload to Overleaf
Preserve the directory structure when uploading (or zip the folder contents):
- `Group02_Final_Slides.tex` — main 13-slide Beamer deck (VinUniversity COMP 2040 lecture template)
- `assets/vinuni_title_bg.jpg` — official VinUni campus + logo title background (from Lecture 6 `.pptx`)
- `plots/io_waiting.pdf` — Experiment 1 waiting-time plot (2×3 small multiples, from `ossim/exp/io_sched.csv`)
- `plots/io_response.pdf` — Experiment 1 response-time plot (2×3 small multiples, from `ossim/exp/io_sched.csv`)

*(Supporting docs not needed by Overleaf: `SPEAKER_NOTES_AND_QA.md`, `README_OVERLEAF.md`.)*

## Overleaf Compile Settings
- **Compiler:** `pdfLaTeX`
- **Main document:** `Group02_Final_Slides.tex`
- **TeX Live version:** default modern TeX Live (uses only standard packages: `carlito`, `inconsolata`, `tikz`, `booktabs`, `tabularx`, `array`, `graphicx`, `amsmath`, `beamer`)
- **Output:** Export PDF for Canvas upload (deadline: **Dec 29, 2026 at 23:59**; group target **22:30**).

## Post-Freeze Placeholders (`% TODO-FREEZE:`)
Search `Group02_Final_Slides.tex` for `% TODO-FREEZE:` after the **Tuesday 17:00** code/experiment freeze:

1. **Slide 6 (Validation):** Update `[TBD]` for Theme 8 & Belady checks and update the `make test` pass count badge from the frozen `main` commit.
2. **Slide 9 (Experiment 2 — Huy):**
   - Upload `paging_faults.pdf` and `paging_util.pdf` to `plots/` and replace both `\placeholderbox` blocks with `\includegraphics[width=\linewidth]{...}`.
   - Fill Clock's 3-frame / 4-frame Belady fault counts and thrashing frame threshold takeaway.
3. **Slide 10 (Experiment 3 — Giang):**
   - Upload `recover_util.pdf` and `recover_lost_cpu.pdf` to `plots/` and replace both `\placeholderbox` blocks with `\includegraphics[width=\linewidth]{...}`.
   - Fill the `Checks (ticks/k)` table row from Giang's committed CSV.
4. **Slide 11 (Live Demo — Giang):**
   - Upload 2 fallback screenshots (Web UI/terminal summary + `DEADLOCK`/`RECOVER` trace) into `assets/` and replace both `\placeholderbox` blocks.
5. **Slide 12 (Work Split — Huy/All):**
   - Fill exact commit counts from `git shortlog -sne` on the frozen `main` commit.
