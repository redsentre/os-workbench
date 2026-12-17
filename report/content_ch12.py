"""Chapters 1 and 2 of the report: introduction and background."""


def add_ch12(b):
    # =====================================================================
    # CHAPTER 1
    # =====================================================================
    b.h1("ch1", "CHAPTER 1", "Introduction",
         "The BCS303 term-work activity asks for one program: the producer–consumer problem using semaphores. OS Workbench makes that program the centre of a small laboratory tool and keeps the other nine experiments as optional extensions.")
    b.p("The producer–consumer problem is the standard example of cooperating processes that share a bounded buffer. The producer places items into the buffer and the consumer removes them. If the buffer is full, the producer must wait; if the buffer is empty, the consumer must wait. The two activities must also be kept out of each other’s critical section while the buffer indices and count are changed. Semaphores provide a compact solution: one counting semaphore tracks free slots, a second tracks ready items, and a binary semaphore provides mutual exclusion.")
    b.p("This project implements that solution as a real C program using POSIX threads and POSIX semaphores. A small local server validates the inputs, runs the compiled program and returns its recorded trace as JSON. A browser interface then replays the trace step by step, so a learner can see the buffer, the three semaphore values, the state of both threads and the exact event at which a thread blocks. The C program remains the only place where the algorithm runs; the browser only draws what the program recorded.")

    b.h2("s1-1", "1.1  Background and Motivation")
    b.p("The BCS303 Operating Systems notes [2] introduce the producer–consumer problem in Module 2 under inter-process communication. They describe a shared-memory circular queue with two indices, <code>in</code> and <code>out</code>, and state two rules: only the producer changes <code>in</code>, and only the consumer changes <code>out</code>. They also distinguish an unbounded buffer, where the consumer may wait for new items, from a bounded buffer, where the producer must also wait when the buffer is full. The laboratory activity listed for the term work is narrower than the full list of ten experiments: it asks for the producer–consumer problem using semaphores.")
    b.p("The standard semaphore solution is given in Silberschatz, Galvin and Gagne [1]. Three semaphores are used: <code>EMPTY</code> is initialised to the buffer capacity, <code>FULL</code> is initialised to zero and <code>MUTEX</code> is initialised to one. The producer waits on <code>EMPTY</code>, then on <code>MUTEX</code>, inserts an item, and signals <code>MUTEX</code> and <code>FULL</code>. The consumer performs the mirror sequence with <code>FULL</code> and <code>EMPTY</code>. The order of the waits matters: a thread must never hold <code>MUTEX</code> while it is blocked on a counting semaphore, because the other thread would then be unable to enter the critical section and release the needed item or slot.")
    b.p("Console output shows only the final result. It hides when a thread blocked, which semaphore reached zero, and how the buffer changed at each step. A visual replay makes those intermediate states observable without changing the algorithm. This is the motivation for OS Workbench: keep the C program authentic and textbook-aligned, and add an interface that explains its execution.")

    b.h2("s1-2", "1.2  Problem Statement and Objectives")
    b.p("The problem is to implement the bounded-buffer producer–consumer problem using semaphores in C, following the BCS303 notes and the Galvin and Gagne textbook, and to present its execution so that every buffer and semaphore transition, including real blocking, can be inspected. The specific objectives are:")
    b.bullets([
        "<b>Implement the main experiment in C.</b> Use a circular buffer of configurable capacity, one producer thread, one consumer thread and the three semaphores <code>EMPTY</code>, <code>FULL</code> and <code>MUTEX</code> with the textbook initial values and wait/signal order.",
        "<b>Record real events, not predictions.</b> Log each produce and consume operation with a full buffer snapshot and semaphore values. Record a wait event only when a thread actually fails to acquire a counting semaphore and blocks.",
        "<b>Provide a safe local runner.</b> Validate every input at a Node.js server, start the compiled binary without a shell, apply a time limit and return the program’s JSON trace unchanged.",
        "<b>Explain the trace visually.</b> Replay the recorded steps in a browser with play, pause, previous, next and restart controls, showing buffer slots, semaphore cards, actor states, narration and an event log.",
        "<b>Verify alignment and correctness.</b> Check the main engine against the notes and textbook, test normal, boundary and invalid inputs, and confirm the invariants on repeated runs.",
        "<b>Keep the wider laboratory list available.</b> Retain the other nine experiments as clearly labelled optional extensions, each aligned with the relevant BCS303 module or textbook definition, without making them part of the main deliverable.",
    ])

    b.h2("s1-3", "1.3  Scope of the Work")
    b.p("The scope is deliberately split into a main deliverable and optional extensions. Table 1.1 records the boundary. The report, the test plan and the results are built around the main experiment. The optional modules are summarised in Sections 2.3, 4.4 and 5.4 so that a reader can see what else the workbench contains and how each module relates to the notes.")
    b.table("Table 1.1  Scope of the project",
            ["Part", "Contents", "Status in this report"],
            [
                ["Main experiment", "Producer–consumer problem using semaphores: bounded circular buffer, producer and consumer threads, <code>EMPTY</code>, <code>FULL</code> and <code>MUTEX</code>, recorded blocking events, browser playback", "Core deliverable; Chapters 2–6"],
                ["Optional extensions", "Process calls (p1); CPU scheduling (p2); FIFO inter-process communication (p4); Banker’s algorithm (p5); contiguous memory placement (p6); page replacement (p7); directory structures (p8); linked file allocation (p9); SCAN disk scheduling (p10)", "Available in the workbench and labelled optional; summarised in Sections 2.3, 4.4 and 5.4"],
                ["Out of scope", "Unbounded buffer; multiple producers or consumers; named semaphores across separate processes; priority or timed semaphores; persistent storage of runs; user accounts", "Not implemented; listed as future work in Section 7.3"],
            ],
            widths=[0.17, 0.55, 0.28], left_cols=[0, 1, 2], small=True)

    b.h2("s1-4", "1.4  Organisation of the Report")
    b.p("Chapter 2 explains the producer–consumer problem as presented in the BCS303 notes, the semaphore solution from Galvin and Gagne, and the alignment of every module with those sources. Chapter 3 presents requirements, architecture, the data contract and the algorithm design. Chapter 4 describes the implementation of the server, the producer–consumer engine, the browser interface and the optional modules. Chapter 5 reports the observed results and discusses them. Chapter 6 records the testing approach, test cases, corrected defects and coverage limits. Chapter 7 concludes the report and lists future work. References, a build and execution guide (Appendix A) and the complete source of the main C engine (Appendix B) follow the chapters.")

    # =====================================================================
    # CHAPTER 2
    # =====================================================================
    b.h1("ch2", "CHAPTER 2", "Background: Producer–Consumer, Semaphores and the Course Notes",
         "This chapter connects the implementation to its two reference points: the BCS303 module notes supplied for the course and the textbook by Silberschatz, Galvin and Gagne.")
    b.p("The chapter first restates the bounded-buffer model from the notes, then explains the three-semaphore solution and why its wait order is safe. It then answers a practical question directly: which parts of the workbench follow the notes and the textbook closely, and which optional modules use a simplified model.")

    b.h2("s2-1", "2.1  The Producer–Consumer Problem in the BCS303 Notes")
    b.p("Module 2 of the BCS303 notes [2] discusses cooperating processes and two forms of inter-process communication: shared memory and message passing. The producer–consumer example is placed under shared memory. The notes describe a producer that puts data into an intermediary buffer and a consumer that takes data out. With an unbounded buffer the consumer may have to wait for new items; with a bounded buffer the producer must also wait when the buffer is full.")
    b.p("The notes implement the buffer as a circular queue with two indices, <code>in</code> and <code>out</code>, and state that only the producer changes <code>in</code> while only the consumer changes <code>out</code>. In their shared-memory example the buffer is full when <code>(in + 1) % BUFFER_SIZE == out</code> and empty when <code>in == out</code>. This convention deliberately leaves one slot unused so that the two conditions can be distinguished without a separate counter. The semaphore version removes that restriction: <code>EMPTY</code> and <code>FULL</code> count free slots and ready items explicitly, so all <code>n</code> slots can be occupied. The circular-queue idea and the ownership of the two indices are unchanged.")
    b.table("Table 2.1  From the notes’ bounded-buffer model to the implemented engine",
            ["Concept in the BCS303 notes", "How the main engine implements it"],
            [
                ["Bounded buffer of fixed size", "Array <code>buffer[MAX_CAP]</code> with capacity chosen by the user (1–8 in the interface)"],
                ["Circular queue with <code>in</code> and <code>out</code>", "<code>in_pos</code> and <code>out_pos</code>, each advanced modulo the capacity"],
                ["Only the producer changes <code>in</code>", "<code>in_pos</code> is modified only inside the producer thread"],
                ["Only the consumer changes <code>out</code>", "<code>out_pos</code> is modified only inside the consumer thread"],
                ["Producer waits when the buffer is full", "Producer waits on <code>EMPTY</code>; a blocked wait is recorded when the buffer is full"],
                ["Consumer waits when the buffer is empty", "Consumer waits on <code>FULL</code>; a blocked wait is recorded when no item is ready"],
                ["Shared data must not be changed by both at once", "<code>MUTEX</code> protects the buffer, both indices and the item count"],
                ["Full/empty test in the notes’ example", "Counting semaphores replace the one-empty-slot test, so all slots can be used"],
            ],
            widths=[0.42, 0.58], left_cols=[0, 1], small=True)

    b.h2("s2-2", "2.2  Semaphores and the Galvin and Gagne Solution")
    b.p("A semaphore is an integer synchronisation variable accessed only through two atomic operations. In the notation of Galvin and Gagne [1], <code>wait(S)</code> decrements the value if it is positive and blocks the caller if it is zero; <code>signal(S)</code> increments the value and wakes a blocked caller if one exists. A semaphore initialised to one acts as a binary lock and is often called a mutex. A semaphore initialised to a positive count is a counting semaphore and controls access to a pool of identical resources, such as free buffer slots.")
    b.p("For the bounded buffer, the three semaphores and their initial values are listed in Table 2.2. The producer and consumer follow the sequence in Algorithm 2.1. The ordering rule is the key design point: the producer waits on <code>EMPTY</code> before it waits on <code>MUTEX</code>, and the consumer waits on <code>FULL</code> before it waits on <code>MUTEX</code>. A thread therefore never holds the mutex while it is blocked on the counting semaphore. If the order were reversed, a producer holding <code>MUTEX</code> and waiting for <code>EMPTY</code> could prevent the consumer from entering the critical section to remove an item and signal <code>EMPTY</code>, which is a deadlock.")
    b.table("Table 2.2  Semaphores used by the main engine",
            ["Semaphore", "Initial value", "Meaning", "Producer action", "Consumer action"],
            [
                ["<code>EMPTY</code>", "capacity <i>n</i>", "Number of free buffer slots", "wait before inserting an item", "signal after removing an item"],
                ["<code>FULL</code>", "0", "Number of items ready to consume", "signal after inserting an item", "wait before removing"],
                ["<code>MUTEX</code>", "1", "Binary lock for the buffer and indices", "wait before changing buffer; signal after", "wait before changing buffer; signal after"],
            ],
            widths=[0.12, 0.13, 0.25, 0.25, 0.25], left_cols=[0, 2, 3, 4], small=True)
    b.code("""
Algorithm 2.1  Bounded-buffer producer–consumer with three semaphores
Initialise: EMPTY <- n, FULL <- 0, MUTEX <- 1; in <- 0, out <- 0

Producer thread (for each item to produce):
    wait(EMPTY)                 // wait for a free slot; blocks if buffer is full
    wait(MUTEX)                 // enter the critical section
        buffer[in] <- item
        in <- (in + 1) mod n
    signal(MUTEX)               // leave the critical section
    signal(FULL)                // one more item is ready

Consumer thread (for each item to consume):
    wait(FULL)                  // wait for a ready item; blocks if buffer is empty
    wait(MUTEX)                 // enter the critical section
        item <- buffer[out]
        out <- (out + 1) mod n
    signal(MUTEX)               // leave the critical section
    signal(EMPTY)               // one more slot is free
""", "Algorithm 2.1  Standard bounded-buffer solution from Galvin and Gagne [1], as implemented in p3")
    b.p("The implementation uses the POSIX interface to these operations: <code>sem_wait()</code> for <code>wait</code>, <code>sem_post()</code> for <code>signal</code> and <code>sem_trywait()</code> for a non-blocking probe. The producer and consumer are POSIX threads created with <code>pthread_create()</code> and joined with <code>pthread_join()</code>. Threads are used instead of separate processes because they share the buffer and semaphores directly, which keeps the program focused on synchronisation; the notes also introduce threads in Module 2. The same semaphore logic would apply to two processes sharing memory, which is noted as future work.")

    b.h2("s2-3", "2.3  Alignment with the Course Notes and the Textbook")
    b.p("The question “does every program follow Galvin and Gagne?” has a precise answer. The main producer–consumer engine follows the textbook’s bounded-buffer semaphore solution and the notes’ circular-buffer model closely. The optional modules follow the definitions in the relevant BCS303 modules and the textbook, but several of them are simplified for a small visual tool. Table 2.3 records the basis and the alignment status of all ten modules.")
    b.table("Table 2.3  Alignment of all modules with the BCS303 notes and Galvin and Gagne",
            ["Module", "Basis in the notes and textbook", "Alignment status"],
            [
                ["p3 Producer–consumer (main)", "Module 2 bounded buffer, circular queue, <code>in</code>/<code>out</code>; Galvin and Gagne three-semaphore solution", "Aligned. Uses all <i>n</i> slots instead of the notes’ one-empty-slot test; threads share the buffer directly"],
                ["p1 Process calls", "Module 2 <code>fork()</code>, <code>exec()</code>, <code>wait()</code>, <code>getpid()</code>, <code>getppid()</code>, <code>exit()</code>", "Aligned. Uses <code>waitpid()</code> and a pipe to capture the child’s output"],
                ["p2 CPU scheduling", "Module 2 scheduling criteria; Galvin and Gagne FCFS, SJF, Priority, Round Robin", "Aligned for FCFS, non-preemptive SJF, non-preemptive Priority and Round Robin; SRTF and preemptive Priority are not included"],
                ["p4 FIFO communication", "Module 2 inter-process communication; laboratory list requires <code>mkfifo</code>, <code>open</code>, <code>read</code>, <code>write</code>, <code>close</code>", "Aligned with the laboratory requirement; the notes describe shared memory and message passing rather than named pipes"],
                ["p5 Banker’s algorithm", "Module 3 safe state, safe sequence and the safety algorithm", "Aligned. A safe sequence is not unique: the engine’s first-fit search gives P2→P4→P1→P3→P5 for the textbook data, while the notes show P1→P3→P4→P2→P0 with zero-based names"],
                ["p6 Memory placement", "Module 3 First Fit, Best Fit and Worst Fit definitions", "Definitions aligned; uses a fixed-block model rather than a full variable-partition allocator with compaction"],
                ["p7 Page replacement", "Module 4 FIFO and LRU page replacement", "Aligned for FIFO and LRU; the Optimal algorithm is not implemented"],
                ["p8 Directory structures", "Module 5 single-level and two-level directories", "Aligned"],
                ["p9 Linked allocation", "Module 5 linked allocation with a pointer in each block", "Core idea aligned; simplified to fixed file lengths and no separate last-block pointer in the directory entry"],
                ["p10 SCAN disk scheduling", "Module 5 SCAN (elevator) algorithm and worked example", "Aligned. Uses the notes’ example (head 53, disk 199, requests 98, 183, 37, 122, 14, 124, 65, 67) and gives 331 cylinders for the upward sweep"],
            ],
            widths=[0.19, 0.36, 0.45], left_cols=[0, 1, 2], small=True)
    b.p("Two points deserve emphasis. First, the optional modules are not required for the main activity, and the report does not depend on them. Second, where a simplification exists it is stated rather than hidden: memory placement uses fixed blocks, linked allocation fixes file sizes in advance, and the scheduler offers the non-preemptive variants of SJF and Priority. These choices keep the optional visual models small and predictable while preserving the definitions from the notes.")

    b.h2("s2-4", "2.4  Existing Tools and the Gap")
    b.p("Textbooks and course notes explain the producer–consumer problem with pseudocode and small traces [1], [2], [3], [4], [10]. Console programs and system-call exercises provide authentic execution but weak observability: the learner sees only printed lines at the end. Visual simulators improve observability, but many of them animate a separate model written in the browser rather than running the student’s C program. Debuggers show real execution but are not organised around semaphore values, buffer slots and algorithm-level steps.")
    b.p("OS Workbench addresses this gap for the specific BCS303 activity. The algorithm runs in C with real threads and semaphores; the server runs the compiled binary and returns its recorded trace; the browser replays that trace with a clear visual model. The same architecture is then reused for the optional experiments, so a learner who wants to explore scheduling, deadlock avoidance, memory or file systems can do so in the same interface, while the report and the primary evaluation stay focused on the producer–consumer problem.")
