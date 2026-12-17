"""Shared details for the OS Workbench mini-project report (producer–consumer focus)."""

TITLE = "OS WORKBENCH: AN INTERACTIVE C AND BROWSER-BASED SIMULATOR FOR THE PRODUCER–CONSUMER PROBLEM USING SEMAPHORES"
TITLE_MIXED = "OS Workbench: An Interactive C and Browser-Based Simulator for the Producer–Consumer Problem Using Semaphores"
TITLE_LINES = [
    "OS WORKBENCH: AN INTERACTIVE C AND",
    "BROWSER-BASED SIMULATOR FOR THE",
    "PRODUCER–CONSUMER PROBLEM",
    "USING SEMAPHORES",
]
SHORT_TITLE = "OS Workbench: Producer–Consumer Simulator"
RUNNING_TITLE = "OS Workbench: Producer–Consumer Simulator"
DEPARTMENT = "Department of Computer Science and Engineering"
COLLEGE = "CMR Institute of Technology"
COLLEGE_LINE = "#132, AECS Layout, IT Park Road, Kundalahalli, Bangalore-560037"
UNIVERSITY = "Visvesvaraya Technological University"
UNIVERSITY_LINE = "Jnana Sangama, Belgaum-590018"
GUIDE = "Prof. Smitha N"
GUIDE_DESIG = "Assistant Professor, Department of CSE"
HOD = "Dr. Prem Kumar Ramesh"
HOD_DESIG = "Professor and Head, Department of CSE"
PRINCIPAL = "Dr. Sanjay Jain"
YEAR = "2026 – 2027"
DEGREE_LINE_1 = "Submitted in partial fulfillment of the requirements for the award of the degree of"
DEGREE_LINE_2 = "Bachelor of Engineering in Computer Science and Engineering"
TEAM = [
    ("CHARITH SIDARTH GOPI NAGABOINA", "1CR25CS037"),
    ("CHETAN B M", "1CR25CS038"),
    ("CHRISTOPHER WILSON", "1CR25CS039"),
    ("DAKSHA P", "1CR25CS040"),
]
TEAM_PLAIN = "CHARITH SIDARTH GOPI NAGABOINA (1CR25CS037), CHETAN B M (1CR25CS038), CHRISTOPHER WILSON (1CR25CS039) and DAKSHA P (1CR25CS040)"

ABSTRACT = [
    "The BCS303 term-work activity asks for one program: the <b>producer–consumer problem using semaphores</b>. The producer and the consumer share a bounded buffer, so the producer must wait when the buffer is full and the consumer must wait when it is empty. This project presents <b>OS Workbench</b>, a laboratory tool that implements that program in C and lets a learner watch every buffer and semaphore change as it happens.",
    "The main engine follows the bounded-buffer model in the BCS303 Module 2 notes and the standard three-semaphore solution in Silberschatz, Galvin and Gagne: <code>EMPTY</code> counts free slots, <code>FULL</code> counts ready items and <code>MUTEX</code> protects the circular buffer. A producer thread and a consumer thread use POSIX threads and <code>sem_wait</code>/<code>sem_post</code>; a non-blocking probe records a wait event only when a thread really blocks. A small Node.js server validates each request, runs the compiled C program and returns its recorded trace as JSON. The browser interface replays that trace step by step, showing the buffer slots, semaphore values, thread states, narration and event log. Nine further experiments from the wider laboratory list are kept as clearly labelled optional extensions.",
    "Thirty-two test cases were executed: nine for the main experiment, server and interface, and twenty-three for the optional modules. All passed after defects found during integration were corrected. Repeated runs of the main engine confirmed the invariants <code>EMPTY + FULL = capacity</code>, <code>0 ≤ count ≤ capacity</code> and produced = consumed = items. With a one-slot buffer and a fast producer, the trace showed the producer blocked on <code>EMPTY</code>; with a slow producer, it showed the consumer blocked on <code>FULL</code>. The report explains the notes alignment, design, implementation, results, testing, limitations and future work, and lists the optional modules with their observed results."
]
KEYWORDS = "Operating systems · producer–consumer problem · semaphores · bounded buffer · POSIX threads · C programming · BCS303 · visual simulation"

DECLARATION = [
    "We, the third-semester students of Computer Science and Engineering at CMR Institute of Technology, Bengaluru, declare that the mini-project work entitled “OS Workbench: An Interactive C and Browser-Based Simulator for the Producer–Consumer Problem Using Semaphores” has been completed under the guidance of " + GUIDE + ", Assistant Professor, Department of Computer Science and Engineering, CMR Institute of Technology, Bengaluru.",
    "This report is submitted in partial fulfillment of the requirements for the award of the degree of Bachelor of Engineering in Computer Science and Engineering of Visvesvaraya Technological University, Belgaum, during the academic year " + YEAR + ". The work described in this report is original and has not been submitted earlier, in whole or in part, to any other university or institution for the award of any degree or diploma.",
]

ACKNOWLEDGEMENT = [
    "We express our sincere gratitude to CMR Institute of Technology, Bengaluru, for providing the laboratory facilities, library access and academic environment needed to complete this mini-project in our third semester.",
    "We thank " + PRINCIPAL + ", Principal, CMR Institute of Technology, for his guidance and encouragement throughout the course. We also thank " + HOD + ", Professor and Head, Department of Computer Science and Engineering, for his support and for arranging the resources required for the project work.",
    "We are deeply grateful to our guide, " + GUIDE + ", Assistant Professor, Department of Computer Science and Engineering, for her patient reviews, clear suggestions and constant encouragement. Her feedback helped us shape the problem statement, organise the technical work and present the results honestly.",
    "We thank all the teaching and technical staff of the Department of Computer Science and Engineering who helped us directly or indirectly during the semester. Finally, we thank our parents and friends for their support and confidence in us.",
]
