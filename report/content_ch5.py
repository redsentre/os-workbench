"""Chapter 5 of the report: results and discussion."""


def add_ch5(b):
    b.h1("ch5", "CHAPTER 5", "Results and Discussion",
         "This chapter reports what the running system produced. Every value and every screenshot comes from the compiled C engines executed through the local server.")
    b.p("The chapter first describes the setup and the three producer–consumer configurations used for the observations. It then presents the default run, the forced producer and consumer waits, and the invariants checked across repeated runs. Section 5.3 discusses the results against the notes and the textbook. Section 5.4 summarises the optional modules and their alignment with the course notes.")

    b.h2("s5-1", "5.1  Experimental Setup")
    b.p("The experiments were run on the Linux environment listed in Table 3.3: Ubuntu 24.04 on x86-64 with GCC 13.3.0 and Node.js 24.22.0. All ten binaries were built with <code>make</code>, the server was started with <code>node server.js</code> on port 3000, and the interface was opened in a Chromium-based browser at a viewport of 1000 by 693 pixels. Full-page screenshots were captured after the playback had been advanced to the required step.")
    b.p("Three producer–consumer configurations were used. The default configuration exercises a normal run with a four-slot buffer, eight items and a producer that is somewhat faster than the consumer. The other two configurations deliberately make one side much faster than the other so that blocking becomes visible. Table 5.1 records the settings.")
    b.table("Table 5.1  Producer–consumer configurations used for the observations",
            ["Configuration", "Capacity", "Items", "Producer delay", "Consumer delay", "Purpose"],
            [
                ["Default", "4", "8", "80 ms", "130 ms", "Normal run; buffer rarely full or empty"],
                ["Producer-fast", "1", "4", "10 ms", "120 ms", "Force the producer to block on <code>EMPTY</code>"],
                ["Consumer-fast", "2", "4", "150 ms", "10 ms", "Force the consumer to block on <code>FULL</code>"],
            ],
            widths=[0.18, 0.1, 0.08, 0.15, 0.15, 0.34], left_cols=[0, 5], small=True)

    b.h2("s5-2", "5.2  Producer–Consumer Results")
    b.p("<b>Default run.</b> With the default inputs the engine recorded 16 events: eight produce events and eight consume events, with no blocked waits. Figure 5.1 shows the trace at step 10 of 16. The producer has just placed item 6 into slot 1; the buffer holds items 5 and 6, so the semaphore cards show <code>EMPTY = 2</code>, <code>FULL = 2</code> and <code>MUTEX = 1</code>. The event log below the playback bar lists the earlier events in the order recorded by the threads, including the alternating produce and consume operations that kept the buffer between zero and two items. At the end of the trace the buffer is empty again, <code>EMPTY</code> has returned to 4 and <code>FULL</code> to 0.")
    b.figure("../screenshots/03-producer-consumer.png", "Fig. 5.1  Main experiment with default inputs at step 10 of 16: semaphore cards, actor states, circular buffer, narration, playback bar and event log.", width=452)
    b.p("<b>Producer blocked on EMPTY.</b> With a one-slot buffer, four items and delays of 10 ms for the producer and 120 ms for the consumer, the producer fills the only slot and then tries to insert the next item. Figure 5.2 shows the trace at step 4 of 10. The buffer is full (1 of 1 occupied), the cards show <code>EMPTY = 0</code>, <code>FULL = 1</code> and <code>MUTEX = 1</code>, the producer card is marked “Blocked on EMPTY” and the narration reads “Producer is blocked: the buffer is full (EMPTY = 0).” The event log shows the earlier produce, consume and produce events, followed by the wait event. The producer resumes only after the consumer removes an item and signals <code>EMPTY</code>; the trace then continues to four produced and four consumed items.")
    b.figure("../screenshots/03b-producer-wait.png", "Fig. 5.2  Producer-fast configuration at step 4 of 10: the producer is blocked on EMPTY because the one-slot buffer is full.", width=452)
    b.p("<b>Consumer blocked on FULL.</b> With a two-slot buffer, four items and delays of 150 ms for the producer and 10 ms for the consumer, the consumer empties the buffer and then tries to remove another item. In the observed runs the engine recorded 11 events, with the consumer blocked on <code>FULL</code> at steps 3, 6 and 9. At each of those steps the buffer was empty, <code>FULL = 0</code>, <code>EMPTY = 2</code> and <code>MUTEX = 1</code>. The consumer resumed after the producer inserted an item and signalled <code>FULL</code>.")
    b.p("Table 5.2 collects the event counts and blocked waits observed in five repeated runs of each configuration. The default and producer-fast runs were identical across the five repetitions. The consumer-fast runs were also identical in that batch; in earlier runs the consumer thread started first and recorded an additional wait at step 1 before the producer had produced anything. Such variation is expected because the operating system schedules the two threads, and it is one reason the interface records the actual trace rather than a predicted one.")
    b.table("Table 5.2  Observed events and blocked waits in repeated runs",
            ["Configuration", "Runs", "Events per run", "Blocked waits observed", "Invariants"],
            [
                ["Default", "5", "16", "None", "Hold in every run"],
                ["Producer-fast", "5", "10", "Producer on <code>EMPTY</code> at steps 4 and 7", "Hold in every run"],
                ["Consumer-fast", "5", "11", "Consumer on <code>FULL</code> at steps 3, 6 and 9", "Hold in every run"],
            ],
            widths=[0.17, 0.08, 0.15, 0.38, 0.22], left_cols=[0, 3, 4], small=True)
    b.p("<b>Invariants.</b> For every event in every run, the number of non-zero buffer entries equalled the recorded <code>count</code> and <code>full</code>, <code>empty</code> equalled capacity minus <code>count</code>, and <code>mutex</code> was 1. Sequence numbers were contiguous from 1 to the number of events, <code>produced</code> and <code>consumed</code> both equalled the requested number of items, and the final buffer was empty. These checks were repeated across fifteen runs (five per configuration) and all passed.")

    b.h2("s5-3", "5.3  Discussion")
    b.p("The results show the three behaviours that the BCS303 notes and Galvin and Gagne describe for a bounded buffer. When the buffer is full, the producer waits; when it is empty, the consumer waits; and while either thread is inside the critical section the other cannot change the buffer. The default run shows the normal case in which the buffer absorbs the short-term speed difference between the threads and no wait is needed. The forced configurations show the boundary cases at capacity one and at an empty buffer, where blocking is unavoidable.")
    b.p("The trace also makes the ordering rule visible. At the producer wait in Figure 5.2, <code>MUTEX</code> is 1: the producer has not acquired the mutex before blocking on <code>EMPTY</code>. This is the property that prevents deadlock. If the producer held <code>MUTEX</code> while waiting for a free slot, the consumer could not enter the critical section to remove an item and signal <code>EMPTY</code>. The same reasoning applies to the consumer and <code>FULL</code>. The engine follows the textbook order, so the mutex is always free when a thread blocks on a counting semaphore.")
    b.p("Compared with the notes’ shared-memory example, the semaphore version keeps the circular queue and the ownership of <code>in</code> and <code>out</code>, but replaces the one-empty-slot full/empty test with explicit counts. This is why the one-slot buffer in Figure 5.2 can be full with one item present, whereas the notes’ test would treat a one-slot array as always full or always empty. The semaphore solution is the standard one for the laboratory activity and uses all <code>n</code> slots.")
    b.p("The main limitation of the experiment is its size: one producer, one consumer, a small buffer and a finite number of items. With these assumptions starvation cannot occur and the program always terminates. The nondeterminism of thread scheduling is a feature for teaching, because it shows that the same program can produce different valid interleavings, but it means that a particular wait position is not guaranteed. The invariants, not the exact event order, are the correct correctness criterion.")

    b.h2("s5-4", "5.4  Optional Modules: Results and Alignment")
    b.p("The nine optional modules remain available in the workbench under the “Optional extensions” group. They are not part of the main activity and are not needed to reproduce the results in Sections 5.2 and 5.3. Table 5.3 records one observed result for each optional module and its alignment with the notes and textbook, as discussed in Section 2.3. The detailed test counts for these modules appear in Table 6.2.")
    b.table("Table 5.3  Optional modules: observed sample results and alignment",
            ["Module", "Observed sample result", "Alignment with notes / textbook"],
            [
                ["p1 Process calls", "Child runs <code>/bin/echo</code> via <code>execl()</code>; captured line “Hello from the exec() child process.”; exit status 0", "Aligned with Module 2 process operations"],
                ["p2 CPU scheduling", "Five-process sample: FCFS average turnaround 13.40; SJF 11.80; Priority 12.20; Round Robin (q = 2) 17.80 with average response 2.80", "Aligned for FCFS, non-preemptive SJF/Priority and Round Robin"],
                ["p4 FIFO communication", "Three messages, 67 bytes written and read, integrity matched; FIFO removed after transfer", "Aligned with the laboratory’s named-pipe requirement"],
                ["p5 Banker’s algorithm", "Safe sequence P2→P4→P1→P3→P5; final work [10, 5, 7]; available [0, 0, 0] reported unsafe", "Aligned with Module 3 safety algorithm; safe sequence is not unique"],
                ["p6 Memory placement", "First Fit: 741 KB used, 959 KB unused, 359 KB internal fragmentation, P4 waiting; Best Fit placed all four; Worst Fit left P4 waiting", "Definitions aligned; fixed-block model"],
                ["p7 Page replacement", "FIFO: 10 faults, 2 hits; LRU: 9 faults, 3 hits on the same 12 references with 3 frames", "Aligned for FIFO and LRU"],
                ["p8 Directory structures", "Two-level query <code>CSE/notes.txt</code> resolved to <code>/CSE/notes.txt</code> in five lookup steps", "Aligned with Module 5 directories"],
                ["p9 Linked allocation", "Chains 0→1→2, 3→4 and 5→6→7→8 on a 12-block disk; 9 used, 3 free", "Core idea aligned; fixed file lengths"],
                ["p10 SCAN disk scheduling", "Head 53, disk 199, upward sweep: order 65, 67, 98, 122, 124, 183, 37, 14; total 331 cylinders; downward sweep 236", "Aligned with the Module 5 SCAN example"],
            ],
            widths=[0.16, 0.47, 0.37], left_cols=[0, 1, 2], small=True)
    b.p("The optional results are included only to show that the wider laboratory list is available and that each module has been exercised. They do not change the conclusion of the report, which rests on the main producer–consumer engine, its trace and its tests.")
