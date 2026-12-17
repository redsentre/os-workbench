/*
 * Experiment 2 - CPU scheduling algorithms
 * Modes: fcfs, sjf (non-preemptive), priority (non-preemptive),
 *        rr (Round Robin, preemptive with a time quantum).
 *
 * Input (stdin):
 *   mode
 *   quantum
 *   n
 *   id arrival burst priority     (n lines)
 * Output: JSON on stdout.
 */
#define _POSIX_C_SOURCE 200809L
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_P 24
#define MAX_G 4096

typedef struct {
    char id[24];
    int arrival;
    int burst;
    int priority;
    int remaining;
    int start;
    int completion;
    int turnaround;
    int waiting;
    int response;
    int queued;
} Process;

typedef struct {
    char pid[24];
    int start;
    int end;
    int idle;
} Segment;

static Process p[MAX_P];
static Segment gantt[MAX_G];
static int gcount = 0;

static void add_segment(const char *pid, int start, int end, int idle) {
    if (end <= start || gcount >= MAX_G) return;
    snprintf(gantt[gcount].pid, sizeof(gantt[gcount].pid), "%s", pid);
    gantt[gcount].start = start;
    gantt[gcount].end = end;
    gantt[gcount].idle = idle;
    gcount++;
}

static void trim(char *s) {
    size_t n = strlen(s);
    while (n > 0 && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t')) s[--n] = '\0';
}

int main(void) {
    char mode[24];
    int quantum = 0, n = 0;
    if (scanf("%23s", mode) != 1) return 1;
    if (scanf("%d", &quantum) != 1) return 1;
    if (scanf("%d", &n) != 1 || n < 1 || n > MAX_P) {
        printf("{\"error\":\"Process count must be between 1 and %d.\"}\n", MAX_P);
        return 0;
    }
    for (int i = 0; i < n; i++) {
        if (scanf("%23s %d %d %d", p[i].id, &p[i].arrival, &p[i].burst, &p[i].priority) != 4) {
            printf("{\"error\":\"Each process needs an id, arrival time, burst time and priority.\"}\n");
            return 0;
        }
        trim(p[i].id);
        if (p[i].arrival < 0 || p[i].arrival > 10000 || p[i].burst <= 0 || p[i].burst > 100) {
            printf("{\"error\":\"Arrival time must be 0-10000 and burst time must be 1-100.\"}\n");
            return 0;
        }
        p[i].remaining = p[i].burst;
        p[i].start = -1;
        p[i].completion = -1;
        p[i].queued = 0;
    }

    int is_rr = strcmp(mode, "rr") == 0;
    int is_sjf = strcmp(mode, "sjf") == 0;
    int is_priority = strcmp(mode, "priority") == 0;
    if (!(is_rr || is_sjf || is_priority || strcmp(mode, "fcfs") == 0)) {
        printf("{\"error\":\"Unknown scheduling algorithm.\"}\n");
        return 0;
    }
    if (is_rr && quantum < 1) {
        printf("{\"error\":\"Time quantum must be at least 1 for Round Robin.\"}\n");
        return 0;
    }

    if (is_rr) {
        int queue[MAX_P * 8], qh = 0, qt = 0;
        int done = 0, completed = 0, t = 0;
        int next_arrival = 0;
        /* indices sorted by arrival, stable */
        int order[MAX_P];
        for (int i = 0; i < n; i++) order[i] = i;
        for (int i = 1; i < n; i++) {
            int key = order[i], j = i - 1;
            while (j >= 0 && (p[order[j]].arrival > p[key].arrival ||
                              (p[order[j]].arrival == p[key].arrival && order[j] > key))) {
                order[j + 1] = order[j];
                j--;
            }
            order[j + 1] = key;
        }
        while (completed < n) {
            if (qh == qt) {
                if (t < p[order[next_arrival]].arrival) {
                    add_segment("IDLE", t, p[order[next_arrival]].arrival, 1);
                    t = p[order[next_arrival]].arrival;
                }
                while (next_arrival < n && p[order[next_arrival]].arrival <= t) {
                    int idx = order[next_arrival++];
                    if (!p[idx].queued && p[idx].remaining > 0) {
                        p[idx].queued = 1;
                        queue[qt++] = idx;
                    }
                }
                if (qh == qt) continue;
            }
            int idx = queue[qh++];
            if (p[idx].remaining <= 0) continue;
            int run = p[idx].remaining < quantum ? p[idx].remaining : quantum;
            if (p[idx].start == -1) {
                p[idx].start = t;
                p[idx].response = p[idx].start - p[idx].arrival;
            }
            int seg_start = t;
            t += run;
            p[idx].remaining -= run;
            /* Add processes that arrived while this slice was running. */
            while (next_arrival < n && p[order[next_arrival]].arrival <= t) {
                int nidx = order[next_arrival++];
                if (!p[nidx].queued && p[nidx].remaining > 0) {
                    p[nidx].queued = 1;
                    queue[qt++] = nidx;
                }
            }
            add_segment(p[idx].id, seg_start, t, 0);
            if (p[idx].remaining == 0) {
                p[idx].completion = t;
                completed++;
                done = 1;
            } else {
                queue[qt++] = idx; /* still flagged as queued; no duplicate nearby */
            }
            (void)done;
        }
    } else {
        /* Non-preemptive algorithms: FCFS, SJF, Priority. */
        int finished[MAX_P] = {0};
        int completed = 0, t = 0;
        while (completed < n) {
            int best = -1;
            for (int i = 0; i < n; i++) {
                if (finished[i] || p[i].arrival > t) continue;
                if (best == -1) {
                    best = i;
                } else if (is_sjf) {
                    if (p[i].burst < p[best].burst ||
                        (p[i].burst == p[best].burst && (p[i].arrival < p[best].arrival ||
                         (p[i].arrival == p[best].arrival && i < best)))) best = i;
                } else if (is_priority) {
                    if (p[i].priority < p[best].priority ||
                        (p[i].priority == p[best].priority && (p[i].arrival < p[best].arrival ||
                         (p[i].arrival == p[best].arrival && i < best)))) best = i;
                } else { /* FCFS: earliest arrival, then input order */
                    if (p[i].arrival < p[best].arrival ||
                        (p[i].arrival == p[best].arrival && i < best)) best = i;
                }
            }
            if (best == -1) {
                int next_t = INT_MAX;
                for (int i = 0; i < n; i++) {
                    if (!finished[i] && p[i].arrival < next_t) next_t = p[i].arrival;
                }
                add_segment("IDLE", t, next_t, 1);
                t = next_t;
                continue;
            }
            p[best].start = t;
            p[best].response = p[best].start - p[best].arrival;
            add_segment(p[best].id, t, t + p[best].burst, 0);
            t += p[best].burst;
            p[best].completion = t;
            p[best].remaining = 0;
            finished[best] = 1;
            completed++;
        }
    }

    double sum_turn = 0, sum_wait = 0, sum_resp = 0;
    int last_end = 0;
    for (int i = 0; i < n; i++) {
        p[i].turnaround = p[i].completion - p[i].arrival;
        p[i].waiting = p[i].turnaround - p[i].burst;
        sum_turn += p[i].turnaround;
        sum_wait += p[i].waiting;
        sum_resp += p[i].response;
        if (p[i].completion > last_end) last_end = p[i].completion;
    }

    const char *label = strcmp(mode, "fcfs") == 0 ? "First Come First Serve" :
                        strcmp(mode, "sjf") == 0 ? "Shortest Job First" :
                        strcmp(mode, "priority") == 0 ? "Priority Scheduling" : "Round Robin";
    printf("{\n");
    printf("  \"algorithm\": \"%s\",\n", label);
    printf("  \"mode\": \"%s\",\n", mode);
    printf("  \"quantum\": %d,\n", is_rr ? quantum : 0);
    printf("  \"processes\": [\n");
    for (int i = 0; i < n; i++) {
        printf("    {\"id\": \"%s\", \"arrival\": %d, \"burst\": %d, \"priority\": %d, \"start\": %d, \"completion\": %d, \"turnaround\": %d, \"waiting\": %d, \"response\": %d}%s\n",
               p[i].id, p[i].arrival, p[i].burst, p[i].priority, p[i].start, p[i].completion,
               p[i].turnaround, p[i].waiting, p[i].response, i + 1 < n ? "," : "");
    }
    printf("  ],\n");
    printf("  \"gantt\": [\n");
    for (int i = 0; i < gcount; i++) {
        printf("    {\"pid\": \"%s\", \"start\": %d, \"end\": %d, \"idle\": %s}%s\n",
               gantt[i].pid, gantt[i].start, gantt[i].end, gantt[i].idle ? "true" : "false",
               i + 1 < gcount ? "," : "");
    }
    printf("  ],\n");
    printf("  \"avg_turnaround\": %.2f,\n", sum_turn / n);
    printf("  \"avg_waiting\": %.2f,\n", sum_wait / n);
    printf("  \"avg_response\": %.2f,\n", sum_resp / n);
    printf("  \"total_time\": %d\n", last_end);
    printf("}\n");
    return 0;
}
