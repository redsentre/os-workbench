"""Chapters 6 and 7, references and appendices of the report."""


def add_ch67(b):
    # =====================================================================
    # CHAPTER 6
    # =====================================================================
    b.h1("ch6", "CHAPTER 6", "Testing",
         "Testing covered the main producer–consumer engine, the server and the interface in detail, and the optional modules at summary level. Thirty-two test cases were executed and all passed after the defects found during integration were corrected.")
    b.p("The purpose of testing was to establish four things: that the main engine follows the semaphore solution and records real blocking, that its trace satisfies the buffer invariants on repeated runs, that the server rejects invalid input safely, and that the interface displays exactly what the engine returned. This chapter describes the approach, lists the test cases and results, records the defects corrected, and states the coverage limits.")

    b.h2("s6-1", "6.1  Testing Approach and Environment")
    b.p("Testing proceeded from the inside outward. First, the compiled programs were run directly from the terminal with representative standard input, and the JSON output was inspected against hand calculations. Next, the server adapters were tested with scripted HTTP requests covering normal, boundary and deliberately invalid bodies. Finally, the browser interface was exercised end to end so that the Run button, playback controls, error messages and responsive layout were observed in a real rendering engine.")
    b.p("The main experiment received the most attention. Because its two threads are scheduled by the operating system, each configuration was run five times and every event was checked for the invariants <code>EMPTY + FULL = capacity</code>, <code>count = FULL = number of items in the buffer</code>, <code>MUTEX = 1</code>, contiguous sequence numbers and <code>produced = consumed = items</code>. The producer-fast and consumer-fast configurations were designed to force blocking on <code>EMPTY</code> and <code>FULL</code> respectively. The optional modules were tested with one or more representative cases each, as recorded in Table 6.2.")
    b.p("The environment is the one in Table 3.3: Ubuntu 24.04 on x86-64, GCC 13.3.0 with <code>-O2 -Wall -Wextra -std=c11</code>, GNU Make 4.3 and Node.js 24.22.0. HTTP tests used a short Python script with the standard <code>urllib</code> client. Interface checks used a Chromium-based browser driven by automation scripts at viewports of 1000 by 693 pixels and 500 by 693 pixels.")

    b.h2("s6-2", "6.2  Test Cases and Results")
    b.p("Table 6.1 lists the nine test cases for the main experiment, the server and the interface. Table 6.2 groups the twenty-three test cases for the optional modules. All cases passed on their final execution.")
    b.table("Table 6.1  Main experiment, server and interface test cases",
            ["ID", "Test condition or input", "Expected result", "Observed result", "Status"],
            [
                ["M1", "Clean build with <code>make clean &amp;&amp; make</code>", "Ten executables in <code>bin/</code>; p3 linked with pthreads; no warnings", "All ten binaries built; GCC printed no warnings with strict flags", "Pass"],
                ["M2", "p3 default: capacity 4, 8 items, delays 80/130 ms", "All items produced and consumed; buffer count stays in 0–4", "16 events in each of 5 runs; 8 produced, 8 consumed; no blocked waits; invariants hold", "Pass"],
                ["M3", "p3 producer-fast: capacity 1, 4 items, delays 10/120 ms", "Producer blocks on EMPTY when the buffer is full", "10 events; Producer blocked on EMPTY at steps 4 and 7; EMPTY = 0, FULL = 1, MUTEX = 1 at the wait", "Pass"],
                ["M4", "p3 consumer-fast: capacity 2, 4 items, delays 150/10 ms", "Consumer blocks on FULL when the buffer is empty", "11 events; Consumer blocked on FULL at steps 3, 6 and 9; FULL = 0, EMPTY = 2, MUTEX = 1 at each wait", "Pass"],
                ["M5", "Invalid capacity: 0 and 9", "HTTP 400 with a specific message; no binary executed", "HTTP 400: “Buffer capacity must be a whole number from 1 to 8.”", "Pass"],
                ["M6", "Invalid items: 0 and 21", "HTTP 400 with a specific message", "HTTP 400: “Number of items must be a whole number from 1 to 20.”", "Pass"],
                ["M7", "Invalid delays: −1 and 1001 ms", "HTTP 400 naming the delay field and range", "HTTP 400: “Producer delay must be a whole number from 0 to 1000.” and the matching consumer-delay message", "Pass"],
                ["M8", "Trace invariants across 15 runs (5 per configuration)", "Buffer count, EMPTY, FULL, MUTEX, sequence numbers and totals are consistent", "All invariants held in every event of all 15 runs; final buffer empty", "Pass"],
                ["M9", "Interface workflow at 1000 × 693 and 500 × 693 px", "Main experiment opens by default; Run completes; playback steps; blocked state is shown; layout adapts", "Main section active by default; Step 10 of 16 matched the JSON; Producer blocked state shown in Fig. 5.2; single-column layout at 500 px", "Pass"],
            ],
            widths=[0.05, 0.2, 0.22, 0.46, 0.07], left_cols=[0, 1, 2, 3, 4], small=True)
    b.table("Table 6.2  Optional module test cases (grouped)",
            ["Module", "Cases", "Coverage and observed outcome", "Result"],
            [
                ["p1 Process calls", "1", "Child runs <code>echo</code> via <code>exec</code>; output captured; exit status 0; seven events", "Pass"],
                ["p2 CPU scheduling", "5", "FCFS, SJF, Priority and Round Robin (q = 2) on the five-process sample; idle-gap case with arrivals 3, 5, 10", "Pass"],
                ["p4 FIFO communication", "2", "Default three-message transfer (67 bytes, matched); messages with quotes, backslash, ampersand and angle brackets preserved", "Pass"],
                ["p5 Banker’s algorithm", "3", "Safe default state; unsafe state with available [0, 0, 0]; maximum smaller than allocation rejected with HTTP 422", "Pass"],
                ["p6 Memory placement", "3", "First Fit, Best Fit and Worst Fit on the same blocks and process sizes; fragmentation metric checked after correction", "Pass"],
                ["p7 Page replacement", "2", "FIFO gives 10 faults and 2 hits; LRU gives 9 faults and 3 hits on the same 12 references with 3 frames", "Pass"],
                ["p8 Directory structures", "2", "Two-level hit <code>CSE/notes.txt</code>; single-level hit <code>lab1.c</code>; missing file reported not found", "Pass"],
                ["p9 Linked allocation", "2", "Three-file chain layout on 12 blocks; insufficient-space case leaves the six-block file unallocated while a later file is placed", "Pass"],
                ["p10 SCAN disk scheduling", "3", "Upward sweep (331 cylinders); downward sweep (236); request equal to the starting head served first (328 cylinders)", "Pass"],
                ["Total", "23", "All optional cases passed after the corrections in Table 6.3", "Pass"],
            ],
            widths=[0.17, 0.07, 0.68, 0.08], left_cols=[0, 2], small=True)

    b.h2("s6-3", "6.3  Defects Corrected")
    b.p("Six defects were found during development and integration. Each was reproduced, corrected at its source and retested. Table 6.3 records them. Two are worth noting: D-01 and D-04 were not algorithm errors but boundary problems between Node.js streams and CSS rules, and D-06 was an interpretation error in a metric rather than a wrong placement decision.")
    b.table("Table 6.3  Defects found, causes and corrections",
            ["ID", "Defect observed", "Cause and correction", "Retest"],
            [
                ["D-01", "Early server runs hung until timeout although the C program worked in a terminal", "The runner did not write the prepared text to the child’s standard input. Replaced it with <code>spawn()</code> and an explicit write before closing stdin", "All endpoints; M2–M4"],
                ["D-02", "Memory map and frame diagrams failed to redraw after running p6 and p7", "Stage containers reused identifiers that already existed on input controls. Renamed the stage containers and updated the renderers", "p6 and p7 tests"],
                ["D-03", "p10 omitted the lower-side service when a request equalled the starting head", "The starting request was served separately but not counted. Corrected the insertion and count", "p10 edge case"],
                ["D-04", "Time-quantum and file-list fields were visible at the wrong times", "A class rule with <code>display:flex</code> overrode the <code>hidden</code> attribute. Added an explicit <code>[hidden]</code> rule", "p2, p8 and interface checks"],
                ["D-05", "Disk tick labels overlapped; long reference lists were hard to edit in one line", "Staggered alternating tick labels and replaced single-line list boxes in p7 and p10 with compact two-row text areas", "p7 and p10 tests"],
                ["D-06", "p6 reported untouched free blocks as internal fragmentation", "The metric summed remaining space over all blocks. Changed the C engine to sum only blocks holding at least one process and kept total unused memory separate", "p6 tests; metric rechecked"],
            ],
            widths=[0.085, 0.235, 0.48, 0.2], left_cols=[0, 1, 2, 3], small=True)

    b.h2("s6-4", "6.4  Coverage and Limitations")
    b.p("The results support three conclusions. The main engine follows the three-semaphore solution and records genuine blocking: the producer blocks when the buffer is full and the consumer blocks when it is empty. The server enforces its validation rules and returns clear errors without starting a binary. The interface displays the engine trace faithfully, including the blocked state, at desktop and narrow widths.")
    b.p("The test programme also has limits that should be stated plainly. It is a set of scripted and manual checks, not an automated regression suite that runs on every build. Interface checks focused on a Chromium-based browser; Firefox and Safari were not tested. The eight-second execution timeout, behaviour under many simultaneous requests, and operation on Windows with WSL were not exercised. Thread interleaving in the main experiment is nondeterministic, so a particular wait position may differ between runs; the invariants, not the exact order, are the correctness criterion. The optional modules were tested at summary level only, and their simplifications are listed in Section 2.3.")

    # =====================================================================
    # CHAPTER 7
    # =====================================================================
    b.h1("ch7", "CHAPTER 7", "Conclusion and Future Work",
         "OS Workbench shows that the BCS303 producer–consumer activity can be implemented as a real C program and still be presented as one clear, inspectable tool.")
    b.p("This chapter closes the report. It restates what was achieved, what the team learned, what the project does not do, and which extensions would add the most value next.")

    b.h2("s7-1", "7.1  Conclusion")
    b.p("The project set out to implement the producer–consumer problem using semaphores in C and to make its execution observable. That objective was met. The main engine uses a bounded circular buffer, one producer thread, one consumer thread and the three semaphores <code>EMPTY</code>, <code>FULL</code> and <code>MUTEX</code> with the initial values and wait/signal order of the Galvin and Gagne solution. It records every produce and consume event with a full buffer snapshot and semaphore values, and it records a wait event only when a thread actually blocks. The circular-queue model and the ownership of the two indices follow the BCS303 Module 2 notes; the semaphore version uses all <code>n</code> slots instead of the notes’ one-empty-slot test.")
    b.p("A small Node.js server validates requests, runs the compiled binary without a shell, enforces a time limit and returns the program’s JSON document unchanged. The browser interface replays that document with a shared playback controller. The main experiment opens by default, carries a clear “Main experiment” label and a scope note, and shows semaphore cards, actor states, buffer slots, narration and the event log. The other nine experiments remain available as optional extensions with their own labels and alignment notes.")
    b.p("Testing covered thirty-two cases: nine for the main experiment, server and interface, and twenty-three for the optional modules. All passed after six defects were corrected. Repeated runs confirmed the invariants <code>EMPTY + FULL = capacity</code>, <code>0 ≤ count ≤ capacity</code> and produced = consumed = items. With a one-slot buffer and a fast producer, the trace showed the producer blocked on <code>EMPTY</code>; with a slow producer, it showed the consumer blocked on <code>FULL</code>. The results match the behaviour described in the notes and the textbook.")

    b.h2("s7-2", "7.2  Learning Outcomes and Team Contributions")
    b.p("The work was divided so that each member owned part of the main experiment and at least one optional module, and everyone contributed to testing and to the report. Table 7.1 lists the main responsibilities.")
    b.table("Table 7.1  Team responsibilities",
            ["Member", "Primary responsibilities"],
            [
                ["1CR25CS037 CHARITH SIDARTH GOPI NAGABOINA", "Project coordination; main engine verification and test scripting; optional scheduling (p2) and SCAN (p10)"],
                ["1CR25CS038 CHETAN B M", "Server validation and process runner; optional process calls (p1) and FIFO communication (p4)"],
                ["1CR25CS039 CHRISTOPHER WILSON", "Main engine trace design and browser playback controller; optional Banker’s algorithm (p5)"],
                ["1CR25CS040 DAKSHA P", "Report figures and formatting; optional memory placement (p6), page replacement (p7), directories (p8) and linked allocation (p9)"],
            ],
            widths=[0.34, 0.66], left_cols=[0, 1])
    b.p("Four learning outcomes stand out. First, the team saw the difference between describing a semaphore solution and running it: the order of the waits, the ownership of the buffer indices and the release of the mutex before blocking all matter in practice. Second, recording a real wait without changing the algorithm required care: the non-blocking probe must not decrement a zero semaphore, and the snapshot must be taken under the mutex. Third, debugging crossed language and process boundaries, from a C index to a JSON adapter to a browser selector and a CSS rule. Fourth, the team learned that presentation choices carry meaning: showing a complete snapshot at every step and pairing colour with text made the blocking behaviour easier to explain than a final table alone.")

    b.h2("s7-3", "7.3  Limitations and Future Work")
    b.p("The main experiment is deliberately small. It uses one producer and one consumer, a buffer of at most eight slots and a finite number of items, so starvation cannot occur and the program always terminates. The threads share memory directly; the notes’ shared-memory example uses separate processes, and the same semaphore logic would apply to processes with a shared mapping. The optional modules are simplified in the ways listed in Section 2.3. The system requires Linux or WSL for the POSIX calls and a local Node.js server, and it does not save runs between sessions.")
    b.p("Several extensions would be natural next steps:")
    b.numbered([
        "<b>Multiple producers and consumers.</b> Allow configurable numbers of producer and consumer threads, with the same three semaphores. The invariants and the trace format would remain valid, and the visual model could show several actor cards.",
        "<b>Processes with shared memory.</b> Replace the two threads with two processes that map a shared buffer and use named semaphores, matching the shared-memory setting of the Module 2 notes more closely.",
        "<b>Priority or timed waits.</b> Add a bounded wait with a timeout and show what happens when a thread gives up, connecting the experiment to deadlock avoidance in Module 3.",
        "<b>Run history and comparison.</b> Save each run’s inputs and trace so that two configurations, such as the default and producer-fast cases, can be compared side by side.",
        "<b>Stronger optional modules.</b> Add preemptive SJF and Priority, the Optimal page replacement algorithm, and a variable-partition memory allocator with compaction.",
        "<b>Automated tests and packaging.</b> Convert the test cases of Chapter 6 into a scripted suite that runs on every build, and provide a one-command launcher and container image.",
    ])

    # =====================================================================
    # REFERENCES
    # =====================================================================
    b.h1("refs", "", "References",
         "Sources are listed in the order in which they are first cited in the text.")
    refs = [
        "[1]  A. Silberschatz, P. B. Galvin, and G. Gagne, <i>Operating System Concepts</i>, 10th ed. Hoboken, NJ, USA: Wiley, 2018.",
        "[2]  K. S. M., <i>Operating Systems BCS303: Module Notes, Modules 1–5</i>. Bengaluru, India: Department of Computer Science and Engineering, SVIT, 2025–26. Course notes supplied for BCS303.",
        "[3]  W. Stallings, <i>Operating Systems: Internals and Design Principles</i>, 9th ed. Harlow, UK: Pearson, 2018.",
        "[4]  A. S. Tanenbaum and H. Bos, <i>Modern Operating Systems</i>, 4th ed. Boston, MA, USA: Pearson, 2015.",
        "[5]  IEEE and The Open Group, <i>IEEE Std 1003.1-2017: Standard for Information Technology — Portable Operating System Interface (POSIX), Base Specifications, Issue 7</i>. New York, NY, USA: IEEE, 2017.",
        "[6]  M. Kerrisk, <i>Linux Programmer’s Manual</i>: fork(2), exec(3), wait(2), pipe(2), mkfifo(3), pthread_create(3), sem_overview(7), sem_wait(3), sem_post(3). [Online]. Available: https://man7.org/linux/man-pages/ (accessed Dec. 2026).",
        "[7]  B. O. Gallmeister, <i>POSIX.4: Programming for the Real World</i>. Sebastopol, CA, USA: O’Reilly &amp; Associates, 1995.",
        "[8]  OpenJS Foundation, <i>Node.js Documentation, Version 24</i>. [Online]. Available: https://nodejs.org/api/ (accessed Dec. 2026).",
        "[9]  Mozilla, <i>MDN Web Docs: Fetch API, CSS Transitions, and SVG</i>. [Online]. Available: https://developer.mozilla.org/ (accessed Dec. 2026).",
        "[10] R. H. Arpaci-Dusseau and A. C. Arpaci-Dusseau, <i>Operating Systems: Three Easy Pieces</i>, version 1.10. Madison, WI, USA: Arpaci-Dusseau Books, 2024. [Online]. Available: https://pages.cs.wisc.edu/~remzi/OSTEP/ (accessed Dec. 2026).",
    ]
    for r in refs:
        b.p(r, cls="ref")

    # =====================================================================
    # APPENDIX A
    # =====================================================================
    b.h1("appa", "APPENDIX A", "Build and Execution Guide",
         "This appendix explains how to compile and run OS Workbench from a fresh copy of the project.")
    b.h2("sa-1", "A.1  Prerequisites and First Run")
    b.p("The project requires a POSIX-compatible operating system (Linux, or Windows with WSL), GCC with the POSIX threads library, GNU Make and Node.js 18 or later. No npm packages are needed to build or run the workbench. The report sources additionally use ReportLab, python-docx and Pillow, but the application itself has no such dependency.")
    b.p("Open a terminal in the <code>os-workbench</code> directory and run the following commands:")
    b.code("""
# 1. Build the ten C engines into bin/
make

# 2. Start the local server on port 3000
node server.js

# 3. Open the printed address in a modern browser
#    http://localhost:3000
""", "Listing A.1  Build and launch commands")
    b.p("The server prints a short start-up message with the address it is listening on. To use a different port, set the environment variable before starting: <code>PORT=8080 node server.js</code>. If the <code>bin/</code> directory is missing or any executable is absent, the server invokes <code>make</code> once at start-up. To rebuild from scratch, run <code>make clean &amp;&amp; make</code>. The server uses only the Node.js built-in modules <code>http</code>, <code>fs</code>, <code>path</code>, <code>child_process</code> and <code>url</code> [8].")
    b.h2("sa-2", "A.2  Using the Workbench")
    b.p("The workbench opens on the main experiment, <b>Producer–consumer using semaphores</b>. The side navigation groups the screens into “Main experiment” and “Optional extensions”. The main section contains a short introduction, a scope note, a configuration panel and an observation panel. The default inputs are pre-filled. Press <b>Run experiment</b> to send the request; the observation panel then appears with the playback bar at Step 1 of N. Playback starts automatically and can be paused, stepped or restarted at any point.")
    b.bullets([
        "<b>Main experiment inputs:</b> buffer capacity (1–8), items to produce (1–20), producer delay and consumer delay (0–1000 ms). Use capacity 1 with delays 10 and 120 ms to see the producer block on <code>EMPTY</code>; use capacity 2 with delays 150 and 10 ms to see the consumer block on <code>FULL</code>.",
        "<b>Playback:</b> Play/Pause toggles automatic stepping; the arrow buttons move one step; Restart returns to Step 1. Manual stepping pauses automatic playback. Running a new experiment always starts from Step 1.",
        "<b>Optional extensions:</b> the nine optional screens work in the same way and carry an “Optional extension” label. They are not required for the main activity.",
        "<b>Errors:</b> if an input is invalid, a message appears directly below the Run button and no result is shown; correct the field and run again.",
        "<b>Navigation:</b> on wide windows the experiment list is always visible in the left rail; on narrower windows a menu button in the top bar opens the same list.",
    ])
    b.h2("sa-3", "A.3  HTTP API and Troubleshooting")
    b.p("The interface uses the same API that can be called from a script. Every experiment endpoint accepts a JSON object and returns a JSON object. A successful request returns HTTP 200 with the engine’s trace. A validation failure returns HTTP 400 with an <code>error</code> string. An engine-level rejection returns HTTP 422 with an <code>error</code> string. Table A.1 lists the endpoints and the main fields.")
    b.table("Table A.1  HTTP endpoints and request body fields",
            ["Endpoint", "Body fields (types and ranges)"],
            [
                ["<code>GET /api/health</code>", "No body; returns <code>{\"ok\":true, ...}</code>"],
                ["<code>POST /api/run/p3</code>", "<code>capacity</code> 1–8; <code>items</code> 1–20; <code>producerDelay</code> and <code>consumerDelay</code> 0–1000 ms"],
                ["<code>POST /api/run/p1</code>", "Empty object <code>{}</code>"],
                ["<code>POST /api/run/p2</code>", "<code>algorithm</code> (“fcfs”, “sjf”, “priority”, “rr”); <code>quantum</code> 1–10 (RR only); <code>processes</code>: 1–8 objects with <code>arrival</code> 0–99, <code>burst</code> 1–30, <code>priority</code> 1–20"],
                ["<code>POST /api/run/p4</code>", "<code>messages</code>: 1–8 single-line strings of 1–120 characters"],
                ["<code>POST /api/run/p5</code>", "<code>allocation</code> and <code>max</code>: 1–8 rows of 1–5 integers 0–99; <code>available</code>: 1–5 integers 0–99"],
                ["<code>POST /api/run/p6</code>", "<code>algorithm</code> (“first”, “best”, “worst”); <code>blocks</code> 1–8 integers 1–5000; <code>processes</code> 1–10 integers 1–5000"],
                ["<code>POST /api/run/p7</code>", "<code>algorithm</code> (“fifo”, “lru”); <code>frames</code> 1–6; <code>references</code> 1–24 integers 0–99"],
                ["<code>POST /api/run/p8</code>", "<code>mode</code> (“single”, “two”); single: <code>files</code> 1–8 names; two: <code>directories</code> 1–5 objects with <code>name</code> and <code>files</code> (0–8 each, at most 20 total); <code>query</code> string"],
                ["<code>POST /api/run/p9</code>", "<code>blocks</code> 6–24; <code>files</code>: 1–6 objects with <code>name</code> and <code>length</code> 1–24"],
                ["<code>POST /api/run/p10</code>", "<code>maxCylinder</code> 50–999; <code>head</code> 0 to maxCylinder; <code>direction</code> (“up”, “down”); <code>requests</code> 1–12 integers in range 0 to maxCylinder"],
            ],
            widths=[0.21, 0.79], left_cols=[0, 1], small=True)
    b.p("For example, the following request runs the main experiment with a one-slot buffer and four items:")
    b.code("""
curl -s -X POST http://localhost:3000/api/run/p3 \\
  -H "Content-Type: application/json" \\
  -d '{"capacity":1,"items":4,"producerDelay":10,"consumerDelay":120}'
""", "Listing A.2  Calling the main experiment endpoint directly")
    b.table("Table A.2  Common problems and remedies",
            ["Symptom", "Likely cause", "Remedy"],
            [
                ["“Server offline” indicator in the top bar", "The Node.js server is not running, or the page was opened directly from a file", "Start <code>node server.js</code> from <code>os-workbench</code> and open <code>http://localhost:3000</code>"],
                ["Server exits with “port in use”", "Another program is listening on port 3000", "Start with a different port: <code>PORT=8080 node server.js</code>"],
                ["Build fails on <code>pthread_create</code> or <code>sem_init</code>", "Compiler flags or POSIX macro not applied", "Build through the supplied <code>Makefile</code>; it sets <code>-pthread</code> and the language standard"],
                ["A wait event does not appear in the default run", "The default timing keeps the buffer between empty and full", "Use capacity 1 with delays 10/120 ms for a producer wait, or capacity 2 with delays 150/10 ms for a consumer wait"],
                ["Ports and style work but a diagram is blank", "A JavaScript error occurred after loading an old cached script", "Reload the page with the cache bypassed (Ctrl+Shift+R) and run the experiment again"],
            ],
            widths=[0.28, 0.29, 0.43], left_cols=[0, 1, 2], small=True)

    # =====================================================================
    # APPENDIX B
    # =====================================================================
    b.h1("appb", "APPENDIX B", "Source Code of the Main Engine",
         "The complete source of the main producer–consumer engine is reproduced below from the submitted file c/p3_producer_consumer.c.")
    b.p("The program is compiled with the supplied <code>Makefile</code> using GCC and the POSIX threads library. It reads four integers from standard input, runs the producer and consumer threads, and prints one JSON document containing the configuration, the produced and consumed counts and the ordered event trace. Section 4.2 explains the design; the listing here is the authoritative version that produced the results in Chapter 5.")
