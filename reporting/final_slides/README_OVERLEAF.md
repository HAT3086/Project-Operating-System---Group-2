# Overleaf Setup & Remaining Freeze Checklist (`reporting/final_slides/`)

This folder is **self-contained** and compiles directly on Overleaf using **`pdfLaTeX`**.

## Files to Upload to Overleaf
Preserve the directory structure when uploading (or zip the folder contents):
- `Group02_Final_Slides.tex` — main 13-slide Beamer deck (VinUniversity COMP 2040 lecture template)
- `Group02_Final_Slides.pdf` — compiled 13-slide final presentation PDF (ready for Canvas submission)
- `assets/vinuni_title_bg.jpg` — official VinUni campus + logo title background
- `assets/webui_deadlock.png` — real Web UI screenshot of `ossim/ui/index.html` (`Deadlock, recovered` at tick 15)
- `plots/io_waiting.pdf` — Experiment 1 waiting-time plot (`ossim/exp/io_sched.csv`)
- `plots/io_response.pdf` — Experiment 1 response-time plot (`ossim/exp/io_sched.csv`)
- `plots/paging_faults.pdf` — Experiment 2 faults vs. frames plot (`ossim/exp/paging.csv`)
- `plots/paging_util.pdf` — Experiment 2 CPU utilization vs. frames plot (`ossim/exp/paging.csv`)
- `plots/theme.pdf` — Experiment 3 (Theme) utilization & lost CPU figure (`ossim/exp/theme.pdf`)

## Overleaf Compile Settings
- **Compiler:** `pdfLaTeX`
- **Main document:** `Group02_Final_Slides.tex`
- **Output:** Export PDF for Canvas upload (deadline: **Dec 29, 2026 at 23:59**; group target **22:30**).

## Final Build Status
Compiled on Overleaf with `pdfLaTeX` (**0 Errors, 0 Warnings, 0 Info**, 13 pages). All three experiments (`io_sched.csv`, `paging.csv`, `theme.csv`), Belady results (`FIFO 9->10`, `LRU 10->8`, `Clock 9->10`), Web UI tick-15 screenshot, and test count (**76 passed, 0 skipped, 0 failed**) are finalized.
