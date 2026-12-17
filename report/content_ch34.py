"""Chapters 3 and 4 of the report: design and implementation."""


def add_ch34(b):
    # =====================================================================
    # CHAPTER 3
    # =====================================================================
    b.h1("ch3", "CHAPTER 3", "System Design and Architecture",
         "The system separates computation, transport and presentation. The C engine computes and records, the local server validates and runs, and the browser replays the returned trace.")
    b.p("OS Workbench is organised as three layers with a single direction of control. The browser collects inputs and requests a run; the local server validates the request and starts the matching C program; the C program performs the real computation or operating-system calls and prints one JSON document; the server parses that document and returns it; the browser stores it and replays it. This chapter defines the requirements, explains the architecture, specifies the data contract, presents the main algorithm and records the development environment.")

    b.h2("s3-1", "3.1  Requirements")
    b.p("<b>Functional requirements.</b> Table 3.1 lists the requirements for the main experiment and the supporting system. Requirements FR-01 to FR-05 define the producer–consumer engine; FR-06 to FR-08 define the server, the interface and the optional modules.")
    b.table("Table 3.1  Functional requirements",
            ["ID", "Requirement", "Component"],
            [
                ["FR-01", "Provide a bounded circular buffer with configurable capacity (1–8 in the interface) and a configurable number of items (1–20)", "p3 engine"],
                ["FR-02", "Initialise <code>EMPTY</code> to the capacity, <code>FULL</code> to 0 and <code>MUTEX</code> to 1, and use the wait/signal order of Algorithm 2.1", "p3 engine"],
                ["FR-03", "Run one producer thread and one consumer thread; only the producer changes <code>in_pos</code> and only the consumer changes <code>out_pos</code>", "p3 engine"],
                ["FR-04", "Record every produce and consume event with a full buffer snapshot and semaphore values; record a wait event only when a thread actually blocks", "p3 engine"],
                ["FR-05", "Return one JSON document containing the configuration, produced and consumed counts, and the ordered event trace", "p3 engine"],
                ["FR-06", "Validate every input for type and range, start the compiled binary without a shell, enforce an 8-second limit and return clear errors", "Server"],
                ["FR-07", "Replay the trace with play, pause, previous, next and restart controls, showing buffer slots, semaphore cards, actor states, narration and event log", "Interface"],
                ["FR-08", "Keep the other nine experiments available as clearly labelled optional extensions, each with its own engine, adapter and visual model", "p1, p2, p4–p10"],
            ],
            widths=[0.08, 0.77, 0.15], left_cols=[0, 1, 2], small=True)
    b.p("<b>Non-functional requirements.</b> The following qualities guided the design:")
    b.bullets([
        "<b>Correctness and authenticity:</b> every value shown in the interface must come from the compiled C program. The browser must not compute or guess algorithm results.",
        "<b>Usability:</b> the main experiment opens by default, carries a clear “Main experiment” label and a short scope note, and can be run with one click using sensible defaults. Errors appear next to the Run button in plain language.",
        "<b>Responsiveness:</b> the C program is small and the server timeout is 8 seconds; playback uses short CSS transitions and an interval of about 0.6–1.05 seconds per step.",
        "<b>Safety and robustness:</b> the server validates all inputs, limits request bodies to 100 KB, starts binaries without a shell, applies a timeout and blocks path traversal when serving static files.",
        "<b>Portability and offline use:</b> the interface uses standard browser features and bundled fonts; the server uses only Node.js built-in modules, so no package download is needed at run time.",
        "<b>Maintainability:</b> each experiment is a separate C file with one purpose; validation and input conversion are centralised in the server; the browser uses one shared playback controller and small render functions.",
    ])

    b.h2("s3-2", "3.2  System Architecture")
    b.p("Figure 3.1 shows the three layers and the interfaces between them. The browser layer contains a configuration panel, an observation stage, a playback controller and an API client. The server layer serves static files, validates and normalises inputs, converts JSON into each program’s stdin format and runs the binary while collecting its output. The engine layer contains the main producer–consumer program and the nine optional programs, together with the Linux services they use.")
    b.figure("assets/fig-architecture.png", "Fig. 3.1  Layered architecture. The main producer–consumer engine (p3) is highlighted; the other nine engines are optional extensions.", width=486)
    b.p("The arrows between layers define a strict contract. The browser sends <code>POST /api/run/:module</code> with a JSON body. The server answers with a JSON result (HTTP 200), a validation error (HTTP 400 or 422) or an execution error (HTTP 500). Between the server and an engine, the contract is standard input and standard output: the server writes plain lines to the child’s stdin and reads one JSON document from its stdout. Standard error is collected for diagnostics but is never mixed into the JSON result.")
    b.p("This arrangement has three practical benefits. Each C program can be compiled and tested from a terminal without the server or browser. The server is the only component that knows both JSON and the stdin formats, so adding an experiment requires one C file, one adapter and one visual module. The browser has no access to the operating system beyond the HTTP API; only the local server starts binaries.")
    b.p("Figure 3.2 traces one run through six stages. The playback model is deliberately separate from the execution model: the JSON trace is stored once, and the play, pause, previous, next and restart controls only change which prefix of that trace is shown. Replaying or stepping back does not run the C program again, just as moving to an earlier step does not undo system calls that already happened.")
    b.figure("assets/fig-lifecycle.png", "Fig. 3.2  Lifecycle of one run and the replay relationship between the browser and the C engine.", width=486)

    b.h2("s3-3", "3.3  Data Contract and Module Design")
    b.p("Every engine returns a JSON object. A successful object contains the final result and, where the concept unfolds over time, an ordered array of steps. Each step carries enough state to redraw the visual model without replaying earlier steps. For the main experiment, every event includes the sequence number, type, actor, item, slot, buffer snapshot, count, the three semaphore values and a message. A wait event uses the same shape with <code>type = \"wait\"</code> and <code>slot = -1</code>:")
    b.code("""
{"seq": 4, "type": "wait", "actor": "Producer", "item": 0, "slot": -1,
 "count": 1, "empty": 0, "full": 1, "mutex": 1, "buffer": [2],
 "message": "Producer is blocked: the buffer is full (EMPTY = 0)."}
""")
    b.p("A full snapshot per event costs only a few bytes for these input sizes and removes any dependence on playback order: the user can jump to any step and the visual model stays consistent. The engine also returns the configuration, <code>produced</code>, <code>consumed</code> and the <code>events</code> array. Table 3.2 summarises the module contract; the main module is listed first and the optional modules follow.")
    b.table("Table 3.2  Module contract: identifiers, inputs and returned traces",
            ["ID", "C binary", "Accepted inputs (validated ranges)", "Trace or result returned"],
            [
                ["p3", "p3_producer_consumer", "Capacity 1–8; items 1–20; producer and consumer delays 0–1000 ms", "Ordered events with buffer snapshot, semaphore values and message; produced and consumed counts"],
                ["p1", "p1_process_calls", "None", "Parent and child PIDs, captured output, exit status, lifecycle events"],
                ["p2", "p2_cpu_scheduling", "Algorithm; quantum 1–10 for RR; 1–8 processes with arrival 0–99, burst 1–30, priority 1–20", "Per-process metrics, Gantt segments including idle gaps, averages"],
                ["p4", "p4_ipc_fifo", "1–8 single-line messages of 1–120 characters", "PIDs, FIFO path, byte counts, sent and received lists, match flag"],
                ["p5", "p5_bankers", "1–8 processes, 1–5 resources; non-negative integers 0–99", "Need matrix, safe sequence, per-step work vectors, unfinished list"],
                ["p6", "p6_memory_allocation", "Strategy; 1–8 blocks and 1–10 processes, each size 1–5000 KB", "Placed block per process, remaining space, fragmentation, unallocated list"],
                ["p7", "p7_page_replacement", "Policy; 1–6 frames; 1–24 references, pages 0–99", "One step per reference with hit flag, victim, frame snapshot and counters"],
                ["p8", "p8_file_organization", "Single or two-level; up to 8 or 5 directories, at most 20 files; query", "Directory contents, lookup steps, found flag, resolved path"],
                ["p9", "p9_linked_allocation", "Disk 6–24 blocks; 1–6 files with unique names and length 1–24", "Block map with owner and next pointer, per-file chains, unallocated list"],
                ["p10", "p10_disk_scan", "Disk 50–999 cylinders; head within disk; direction up or down; 1–12 requests", "Movement steps with distance, service order, total seek distance"],
            ],
            widths=[0.06, 0.23, 0.30, 0.41], left_cols=[0, 1, 2, 3], small=True)

    b.h2("s3-4", "3.4  Algorithm Design")
    b.p("Algorithm 2.1 gives the textbook producer–consumer logic. The engine adds a small observation layer without changing that logic. Before a thread calls the blocking <code>sem_wait()</code> on <code>EMPTY</code> or <code>FULL</code>, it performs a non-blocking <code>sem_trywait()</code>. If the probe succeeds, the thread already holds the resource and proceeds exactly as a successful <code>wait</code> would. If the probe fails, the semaphore value was zero, so the thread records a wait event and then calls the ordinary blocking <code>sem_wait()</code>. The probe never decrements a semaphore that is zero, so the algorithm’s state is unchanged.")
    b.code("""
Algorithm 3.1  Observation probe used around each counting-semaphore wait
1  if sem_trywait(S) succeeds:
2      proceed as after a normal wait(S)
3  else:
4      record a wait event for this actor and semaphore S
5      sem_wait(S)              // the real blocking wait
6  wait(MUTEX); ... critical section ...; signal(MUTEX)
""", "Algorithm 3.1  Recording a real blocked wait without changing the semaphore solution")
    b.p("The wait snapshot is taken while holding <code>MUTEX</code>, so the buffer and the derived <code>EMPTY</code> and <code>FULL</code> values are consistent. The mutex is released before the thread blocks on the counting semaphore, which preserves the ordering rule from Section 2.2. Event logging uses a separate <code>log_lock</code> mutex so that appending to the trace never interferes with the buffer mutex. The invariants checked after every event are <code>EMPTY + FULL = capacity</code>, <code>0 ≤ count ≤ capacity</code>, <code>MUTEX = 1</code> and, at the end, <code>produced = consumed = items</code>.")

    b.h2("s3-5", "3.5  Development Environment")
    b.p("The project builds with one command and runs with one command. The <code>Makefile</code> compiles the ten programs into <code>bin/</code> and links the producer–consumer engine with <code>-pthread</code>; the server checks for missing binaries at start-up and runs <code>make</code> automatically if any are absent. Table 3.3 records the environment used for development and testing.")
    b.table("Table 3.3  Development and test environment",
            ["Item", "Observed environment"],
            [
                ["Operating system", "Ubuntu 24.04 on x86-64 (Linux kernel 6.x)"],
                ["C toolchain", "GCC 13.3.0 with <code>-O2 -Wall -Wextra -std=c11</code>; GNU Make 4.3"],
                ["Server runtime", "Node.js 24.22.0 using only built-in modules"],
                ["Browser", "Chromium-based browser at a 1000 × 693 px viewport (also checked at 500 × 693 px)"],
                ["Report tools", "Python 3.12 with ReportLab, python-docx and Pillow"],
            ],
            widths=[0.24, 0.76], left_cols=[0, 1], small=True)
    b.code("""
os-workbench/
├── Makefile                  # builds all ten C engines into bin/
├── server.js                 # HTTP server, validation, adapters, process runner
├── c/                        # p3_producer_consumer.c (main) + nine optional engines
├── bin/                      # compiled executables (created by make)
├── public/                   # index.html, styles.css, app.js, fonts.css, fonts/
├── screenshots/              # captures used in this report
└── report/                   # report sources, diagrams and output files

Build:   make
Run:     node server.js          (then open http://localhost:3000)
""", "Listing 3.1  Project layout and primary commands")

    # =====================================================================
    # CHAPTER 4
    # =====================================================================
    b.h1("ch4", "CHAPTER 4", "Implementation",
         "This chapter describes how the server, the producer–consumer engine, the browser interface and the optional modules were built. Code excerpts are taken from the submitted source and shortened only by removing surrounding validation or formatting statements.")
    b.p("All C engines follow the same pattern: read structured values from standard input, reject invalid values with a one-line JSON error, perform the computation while recording the trace, and print one JSON document on standard output. The server mirrors every input rule before a process is started, so a malformed request never reaches a C program.")

    b.h2("s4-1", "4.1  Server and Request Pipeline")
    b.p("The server is a single file, <code>server.js</code>, of about 360 lines using Node.js built-in modules. Requests to <code>/api/health</code> return a liveness object. Requests to <code>/api/run/&lt;module&gt;</code> are read with a 100 KB body limit, parsed as JSON, validated and converted by a per-module adapter. Everything else is served as a static file from <code>public/</code>; the resolved path is checked so that it remains inside that directory.")
    b.p("For the main experiment the adapter requires four integers: capacity 1–8, items 1–20, producer delay 0–1000 ms and consumer delay 0–1000 ms. It builds the stdin line <code>capacity items producerDelay consumerDelay</code>. The process runner starts the binary with <code>spawn()</code> — no shell is involved — writes the prepared input to stdin, collects stdout and stderr, and kills the child if it exceeds eight seconds. On a zero exit code the stdout is parsed as JSON; if the parsed object contains an <code>error</code> property the server answers with HTTP 422, otherwise it returns the object with HTTP 200.")
    b.code("""
const child = spawn(binPath, spec.args, { cwd: ROOT, stdio: ['pipe', 'pipe', 'pipe'] });
let stdout = '', stderr = '', timedOut = false;
const timer = setTimeout(() => { timedOut = true; child.kill('SIGKILL'); }, 8000);

child.on('close', (code) => {
  clearTimeout(timer);
  if (timedOut || code !== 0) return sendError(res, 500, 'Execution failed');
  const parsed = JSON.parse(stdout);          // one JSON document per run
  if (parsed.error) return sendJson(res, 422, parsed);
  sendJson(res, 200, parsed);
});
child.stdout.on('data', (chunk) => { stdout += chunk; });
child.stderr.on('data', (chunk) => { stderr += chunk; });
child.stdin.on('error', () => {});
child.stdin.end(spec.input);
""", "Listing 4.1  Process runner in server.js (simplified)")
    b.p("When a rule fails, the server returns HTTP 400 with a sentence that names the field and its valid range, for example “Buffer capacity must be a whole number from 1 to 8.” The interface shows that sentence directly under the Run button and does not start an animation.")

    b.h2("s4-2", "4.2  Producer–Consumer Engine")
    b.p("The main engine is <code>c/p3_producer_consumer.c</code>. Its global state consists of the buffer array, <code>in_pos</code>, <code>out_pos</code>, <code>item_count</code>, the next item number, the three semaphores and a separate <code>log_lock</code> mutex for the event array. Each event stores the sequence number, type, actor, item, slot, a full copy of the buffer, the count, the three semaphore values and a short message. The buffer is zero-initialised and consumed slots are reset to zero, so the interface can draw empty slots distinctly from items numbered from one.")
    b.p("<code>main()</code> reads the four integers, validates them again, initialises the semaphores, creates the two threads, joins both, destroys the semaphores and prints the JSON document. Listing 4.2 shows the initialisation and the producer loop; Listing 4.3 shows the consumer loop. Both loops follow Algorithm 2.1 exactly, with the observation probe from Algorithm 3.1 placed around the counting-semaphore wait.")
    b.code("""
sem_init(&sem_empty, 0, (unsigned)cap);   // all slots free
sem_init(&sem_full, 0, 0);                // no items ready
sem_init(&sem_mutex, 0, 1);               // critical section unlocked

/* Producer thread: one iteration per item */
if (sem_trywait(&sem_empty) != 0) {       // buffer is full: record and block
    add_wait_event("Producer", "EMPTY");
    sem_wait(&sem_empty);
}
sem_wait(&sem_mutex);
buffer[in_pos] = item;
int slot = in_pos;
in_pos = (in_pos + 1) % cap;
item_count++;
record_event("produce", "Producer", item, slot);   // snapshot under MUTEX
sem_post(&sem_mutex);
sem_post(&sem_full);
delay_ms(prod_delay);
""", "Listing 4.2  Semaphore initialisation and producer critical section in p3_producer_consumer.c")
    b.code("""
/* Consumer thread: one iteration per item */
if (sem_trywait(&sem_full) != 0) {        // buffer is empty: record and block
    add_wait_event("Consumer", "FULL");
    sem_wait(&sem_full);
}
sem_wait(&sem_mutex);
int item = buffer[out_pos];
int slot = out_pos;
buffer[out_pos] = 0;
out_pos = (out_pos + 1) % cap;
item_count--;
record_event("consume", "Consumer", item, slot);   // snapshot under MUTEX
sem_post(&sem_mutex);
sem_post(&sem_empty);
delay_ms(cons_delay);
""", "Listing 4.3  Consumer critical section in p3_producer_consumer.c")
    b.p("The helper <code>add_wait_event()</code> takes a snapshot while holding <code>sem_mutex</code>, releases the mutex, appends the wait event under <code>log_lock</code> and returns; the caller then performs the real <code>sem_wait()</code>. The snapshot therefore shows the state that caused the block: for a producer wait, <code>EMPTY = 0</code> and the buffer is full; for a consumer wait, <code>FULL = 0</code> and the buffer is empty. <code>record_event()</code> is called while the thread still holds <code>sem_mutex</code>, so the buffer snapshot, count and semaphore values belong to the same instant. The logging mutex is held only for the short append, so it does not serialise the buffer operations.")
    b.p("After both threads finish, the engine prints the configuration, <code>produced</code>, <code>consumed</code> and the event array. Because the two threads are scheduled by the operating system, the interleaving can differ between runs. The invariants do not depend on the interleaving: the buffer never overflows or underflows, <code>EMPTY + FULL = capacity</code> at every event, and both counts equal the requested number of items at the end.")

    b.h2("s4-3", "4.3  Browser Interface and Playback")
    b.p("The interface is a single-page application in three files: <code>index.html</code> (navigation and ten experiment sections), <code>styles.css</code> (design system and visual models) and <code>app.js</code> (API client, playback controller and one render function per module). It uses no framework and no build step. The visual identity is restrained for an academic tool: a warm paper background, a dark ink navigation rail, one deep teal accent for primary actions and active states, and ochre for waiting or optional labels. Newsreader is used for page titles, IBM Plex Sans for interface text and IBM Plex Mono for values, code and labels; all fonts are bundled with the interface.")
    b.p("The navigation is grouped into “Main experiment” and “Optional extensions”. The producer–consumer section opens by default and carries a “Main experiment · BCS303 activity” label and a short scope note. Each optional section carries an “Optional extension” label. Within the main section, the observation stage shows three semaphore cards, the producer and consumer actor cards, the circular buffer slots, a narration line, the playback bar and the recorded event log. The buffer slots are drawn from the snapshot in the current event, so stepping backwards restores the earlier buffer exactly.")
    b.p("A shared <code>Player</code> class implements the playback controls. It holds the current step, a timer and a render callback, and it is destroyed and recreated on each run so that no stale timer can update a new result:")
    b.code("""
class Player {
  constructor(mount, { total, render, speed = 800, auto = true }) {
    this.total = total; this.render = render; this.speed = speed;
    this.current = 0; this.playing = false; this.timer = null;
    // ... build restart / previous / play / next controls and progress track ...
    this.set(0, null);
    if (auto) this.play();
  }
  set(index, prev) { this.current = clamp(index, 0, this.total);
    this.render(this.current, prev); this.updateUI(); }
  tick() { this.timer = setTimeout(() => { /* advance one step, or stop at end */ }, this.speed); }
  action(act) { /* restart, prev, next or play/pause; manual moves pause playback */ }
  destroy() { this.destroyed = true; this.playing = false; clearTimeout(this.timer); }
}
""", "Listing 4.4  Structure of the shared playback controller in public/app.js (abridged)")
    b.p("Controls are native buttons, selects and inputs with visible focus rings and labels. Each visual model also has a textual narration line and event log, so meaning does not depend on colour alone. At narrow widths the side navigation collapses behind a menu button, the configuration and observation panels stack vertically, and the buffer slots reflow. The interface makes no network requests other than to its own server.")

    b.h2("s4-4", "4.4  Optional Extension Modules")
    b.p("The nine optional modules are kept in the same workbench and use the same server contract and playback controller. They are not required for the main activity, and the report evaluates them only at summary level. Table 4.1 lists what each optional module adds and the main implementation choice that affects its alignment with the notes.")
    b.table("Table 4.1  Optional extension modules",
            ["Module", "What it adds", "Implementation note"],
            [
                ["p1 Process calls", "Parent creates a child with <code>fork()</code>; the child runs <code>/bin/echo</code> with <code>execl()</code>; the parent waits and captures output through a pipe", "Uses <code>waitpid()</code>; reports child exit status and seven lifecycle events"],
                ["p2 CPU scheduling", "FCFS, SJF, Priority and Round Robin on a configurable process set", "SJF and Priority are non-preemptive; Round Robin uses a configurable quantum and records idle gaps"],
                ["p4 FIFO communication", "Writer child and reader parent exchange messages through a named pipe", "Uses <code>mkfifo</code>, <code>open</code>, <code>write</code>, <code>read</code>, <code>close</code> and <code>unlink</code>; checks byte integrity"],
                ["p5 Banker’s algorithm", "Safe-state check with need matrix, safe sequence and work vectors", "Follows the Module 3 safety algorithm; reports unfinished processes for unsafe states"],
                ["p6 Memory placement", "First Fit, Best Fit and Worst Fit on fixed blocks", "Fixed-block model with remaining space and internal fragmentation; no compaction"],
                ["p7 Page replacement", "FIFO and LRU on a reference string with a fixed number of frames", "Records hit/miss, victim and frame snapshot for every reference"],
                ["p8 Directory structures", "Single-level and two-level directory lookup", "Resolves a directory before a file in two-level mode and lists lookup steps"],
                ["p9 Linked allocation", "Block chains with next pointers for several files", "Fixed file lengths; last block stores <code>NULL</code>; files that do not fit are left unallocated"],
                ["p10 SCAN disk scheduling", "Elevator sweep in a chosen direction with boundary turn", "Matches the Module 5 example; handles a request at the starting head"],
            ],
            widths=[0.17, 0.43, 0.40], left_cols=[0, 1, 2], small=True)
