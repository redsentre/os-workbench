# OS Workbench

**OS Workbench: An Interactive C and Browser-Based Simulator for the Producer–Consumer Problem Using Semaphores**

Mini-project for the Operating Systems laboratory, Department of Computer Science and Engineering, CMR Institute of Technology, Bengaluru (Visvesvaraya Technological University, Belgaum), academic year 2026 – 2027.

| Member | USN |
|---|---|
| Charith Sidarth Gopi Nagaboina | 1CR25CS037 |
| Chetan B M | 1CR25CS038 |
| Christopher Wilson | 1CR25CS039 |
| Daksha P | 1CR25CS040 |

Guide: **Prof. Smitha N**, Assistant Professor, Department of CSE.

OS Workbench is built around the BCS303 term-work activity: the **producer–consumer problem using semaphores**. The main experiment (`p3`) is a compiled C program with POSIX threads and semaphores; nine further experiments from the wider laboratory list are kept as clearly labelled optional extensions. Every result and animation is computed by the C engine and replayed from its JSON trace; the browser never simulates an algorithm on its own.

## What is included

```
os-workbench/
├── Makefile                  # builds all ten C engines into bin/
├── server.js                 # HTTP server, validation, adapters, process runner
├── README.md
├── c/                        # ten C engines (p1 ... p10)
├── bin/                      # compiled executables (created by make)
├── public/                   # index.html, styles.css, app.js, fonts.css, fonts/, favicon.svg
├── screenshots/              # main captures (03, 03b) and optional captures (01, 02, 04 ... 10)
└── report/                   # report sources, diagrams and output files
    ├── OS_Workbench_Project_Report.pdf    # primary deliverable, 38 pages
    ├── OS_Workbench_Project_Report.docx   # editable companion
    ├── build_report_pdf.py, build_docx.py, report_content.py
    ├── content_ch12.py, content_ch34.py, content_ch5.py, content_ch67.py
    ├── meta.py, report_blocks.py, make_diagrams.py, assets/
    └── README.md
```

## Requirements

- Linux (Ubuntu 22.04 or later) or Windows with WSL. Experiments 1, 3 and 4 use POSIX process, thread and FIFO interfaces.
- GCC with POSIX threads support and GNU Make.
- Node.js 18 or later. The server uses only built-in modules; there are no npm dependencies.
- A current browser (Chrome, Edge or Firefox) with JavaScript enabled.

For rebuilding the report only: Python 3.10+ with `reportlab`, `python-docx` and `Pillow`.

## Quick start

Run these commands from the `os-workbench` directory:

```bash
make                 # build the ten C engines into bin/
node server.js       # start the local server on http://localhost:3000
```

Open `http://localhost:3000`. The workbench opens on the main experiment, **Producer–consumer using semaphores**. The side navigation groups the screens into **Main experiment** and **Optional extensions**; use the menu button (top left) on narrow windows. Each screen has a **Configure** panel on the left and an **Observation** panel on the right. The default inputs are ready, so pressing **Run experiment** produces a result with one click. Playback controls (Restart, Previous, Play/Pause, Next) work on the recorded trace and do not re-run the C program.

To use another port: `PORT=8080 node server.js`. To rebuild from scratch: `make clean && make`. The server invokes `make` at start-up if any binary is missing.

## Experiments

`p3` is the main experiment required by the BCS303 activity. The other nine are optional extensions kept for the wider laboratory list.

| # | Topic | C engine | Key idea / APIs |
|---|---|---|---|
| 01 (optional) | Process creation and system calls | `p1_process_calls` | `pipe`, `fork`, `dup2`, `execl("/bin/echo", ...)`, `getpid`, `getppid`, `waitpid`; captures real child output and exit status |
| 02 (optional) | CPU scheduling | `p2_cpu_scheduling` | FCFS, non-preemptive SJF, non-preemptive Priority; Round Robin with configurable quantum; idle gaps; Gantt segments and per-process metrics |
| 03 (main) | Producer–consumer | `p3_producer_consumer` | Real `pthread` producer and consumer; `EMPTY`, `FULL` and `MUTEX` semaphores; records buffer snapshots and genuine blocked waits via `sem_trywait` |
| 04 (optional) | IPC with a named pipe | `p4_ipc_fifo` | Writer child and reader parent exchange messages with `mkfifo`, `open`, `write`, `read`, `close`, `unlink`; checks byte integrity |
| 05 (optional) | Banker’s algorithm | `p5_bankers` | Need matrix, safety algorithm, safe sequence, work vector per step, unsafe states and invalid-max detection |
| 06 (optional) | Contiguous memory placement | `p6_memory_allocation` | First Fit, Best Fit, Worst Fit; block remaining space, internal fragmentation and unallocated processes |
| 07 (optional) | Page replacement | `p7_page_replacement` | FIFO and LRU with per-reference hit/miss, victim and frame snapshots |
| 08 (optional) | Directory structures | `p8_file_organization` | Single-level and two-level directory search with lookup steps and resolved path |
| 09 (optional) | Linked file allocation | `p9_linked_allocation` | Block chains with next pointers, `NULL` terminator and graceful handling of insufficient space |
| 10 (optional) | SCAN disk scheduling | `p10_disk_scan` | Up/down sweep, boundary turn, service order and total head movement; handles a request at the starting head |

## How it works

1. The browser sends `POST /api/run/<module>` with a JSON body.
2. `server.js` validates every field (types, ranges, list lengths, matrix shapes, names), converts the body to the line-oriented stdin expected by the selected C program, and starts the binary with `spawn()` (no shell).
3. The C engine performs the computation or operating-system calls, records a trace, and prints one JSON document on stdout. The server applies an 8-second timeout, parses stdout and returns the JSON object unchanged.
4. The browser stores the trace and the shared `Player` steps through it, calling a render function for that experiment on each step.

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Liveness check used by the interface status indicator |
| `POST /api/run/p1` … `/api/run/p10` | Run one experiment (p1 takes `{}`) |

HTTP 200 returns the engine result; HTTP 400 returns a validation error (`{"error": "..."}`); HTTP 422 returns an engine-level rejection such as an impossible Banker state; HTTP 500 indicates an execution failure. Body size is capped at 100 KB, static files are served only from `public/`, and paths outside it are refused. See Appendix A of the report (Table A.1) for the complete field list and ranges.

## Testing

Thirty-two test cases were executed: nine for the main experiment, server and interface, and twenty-three for the optional modules. All passed after the corrections recorded in Chapter 6 of the report. Scripted checks used `curl`/Python `urllib` against the API; interface checks used a Chromium-based browser at 1000 × 693 px and 500 × 693 px viewports. The test programme is not an automated regression suite, and Firefox, Safari, WSL and heavy concurrent load were not exercised.

Defects found and corrected during integration:

- the process runner did not write prepared stdin to the child (fixed by using `spawn()` and closing stdin explicitly);
- duplicate element IDs between input controls and p6/p7 stage containers;
- SCAN omitted the lower-side service when a request equalled the starting head;
- a CSS rule overrode the `hidden` attribute on conditional fields;
- overlapping disk tick labels and single-line list editors for long reference lists;
- p6 counted untouched free blocks as internal fragmentation. The C engine now sums remaining space only in occupied blocks; the UI shows total unused memory with internal fragmentation as a sub-label.

## Report

- **`report/OS_Workbench_Project_Report.pdf`** — primary deliverable, 38 pages: front matter i–vi (cover, certificate, declaration, acknowledgement, abstract, one-page table of contents on vi) and main matter Page 1–32 (Chapters 1–7, References, Appendix A build guide, Appendix B full source of `c/p3_producer_consumer.c`). The report is structured around the producer–consumer experiment; the optional modules are summarised in Sections 2.3, 4.4 and 5.4. The table of contents is static with verified page numbers and PDF bookmarks.
- **`report/OS_Workbench_Project_Report.docx`** — same content in editable Word form. It uses a Word TOC field: open it in Word, right-click the table of contents and choose **Update Field** (or select all and press F9) to generate page numbers; the DOCX was checked structurally but not rendered in Microsoft Word.

To rebuild the report from source (from the `report` directory):

```bash
pip install reportlab python-docx pillow
python3 make_diagrams.py        # regenerates report/assets/fig-*.png (optional)
python3 build_report_pdf.py     # two-pass build -> OS_Workbench_Project_Report.pdf
python3 build_docx.py           # -> OS_Workbench_Project_Report.docx
```

Report sources:

- `meta.py` — title, team, college, guide, abstract, declaration, acknowledgement.
- `report_blocks.py` — small block model shared by both builders.
- `content_ch12.py`, `content_ch34.py`, `content_ch5.py`, `content_ch67.py` — report text, tables and code excerpts.
- `report_content.py` — assembles the blocks and appends Appendix B source directly from `c/`.
- `build_report_pdf.py` — ReportLab builder using the bundled IBM Plex and Newsreader fonts.
- `build_docx.py` — python-docx builder (Calibri, Georgia, Consolas).
- `assets/fig-architecture.png`, `assets/fig-lifecycle.png` — diagrams; screenshots are read from `../screenshots/`.

## Known limitations

- Requires Linux/WSL for the POSIX-based engines and a local Node.js server; there is no standalone executable.
- Input limits (for example 8 processes, 6 frames, 24 references, 24 disk blocks) keep the visuals readable and the C engines simple.
- SJF and Priority are non-preemptive; only Round Robin is preemptive.
- The main experiment uses one producer and one consumer; thread interleavings can differ between runs, while the invariants (buffer bounds, produced = consumed = items, empty buffer at the end) hold.
- The Banker editor is fixed at five processes and three resources; the C engine accepts up to eight processes and five resources.
- File-system and disk experiments are abstract simulations, not operations on real storage. Results are not persisted between sessions.
