/*
 * Experiment 10 - SCAN disk scheduling (elevator algorithm)
 * Input (stdin):
 *   max_cylinder
 *   initial_head
 *   direction up|down
 *   request_count
 *   requests...
 * Output: JSON movement steps, service order and total head movement.
 *
 * The head travels in the chosen direction to the end of the disk (0 or
 * max_cylinder), serving requests on the way, then reverses and serves the
 * remaining requests. Duplicate requests are served once.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_REQ 64
#define MAX_STEPS 80

static int cmp_int(const void *a, const void *b) {
    int x = *(const int *)a, y = *(const int *)b;
    return (x > y) - (x < y);
}

int main(void) {
    int max_cyl, head, dir_up, n;
    char dir[12];
    if (scanf("%d", &max_cyl) != 1 || max_cyl < 10 || max_cyl > 10000) {
        printf("{\"error\":\"Maximum cylinder must be from 10 to 10000.\"}\n");
        return 0;
    }
    if (scanf("%d", &head) != 1 || head < 0 || head > max_cyl) {
        printf("{\"error\":\"Initial head position must be between 0 and the maximum cylinder.\"}\n");
        return 0;
    }
    if (scanf("%11s", dir) != 1) return 1;
    dir_up = strcmp(dir, "up") == 0;
    if (!dir_up && strcmp(dir, "down") != 0) {
        printf("{\"error\":\"Direction must be up or down.\"}\n");
        return 0;
    }
    if (scanf("%d", &n) != 1 || n < 1 || n > MAX_REQ) {
        printf("{\"error\":\"Provide 1-%d disk requests.\"}\n", MAX_REQ);
        return 0;
    }
    int raw[MAX_REQ];
    for (int i = 0; i < n; i++) {
        if (scanf("%d", &raw[i]) != 1 || raw[i] < 0 || raw[i] > max_cyl) {
            printf("{\"error\":\"Every request must be between 0 and the maximum cylinder.\"}\n");
            return 0;
        }
    }
    qsort(raw, (size_t)n, sizeof(int), cmp_int);
    /* Remove duplicates while keeping sorted order. */
    int req[MAX_REQ], rn = 0;
    for (int i = 0; i < n; i++) {
        if (rn == 0 || req[rn - 1] != raw[i]) req[rn++] = raw[i];
    }

    int order[MAX_REQ], on = 0;
    int path[MAX_STEPS], pn = 0;
    int step_from[MAX_STEPS], step_to[MAX_STEPS], step_dist[MAX_STEPS], step_served[MAX_STEPS];
    int sn = 0;
    int ttl = 0;
    path[pn++] = head;

    /* Decide the sequence of target cylinders. */
    int targets[MAX_STEPS], tn = 0;
    if (dir_up) {
        for (int i = 0; i < rn; i++) if (req[i] >= head) targets[tn++] = req[i];
        if (tn == 0 || targets[tn - 1] != max_cyl) targets[tn++] = max_cyl;
        for (int i = rn - 1; i >= 0; i--) if (req[i] < head) targets[tn++] = req[i];
    } else {
        for (int i = rn - 1; i >= 0; i--) if (req[i] <= head) targets[tn++] = req[i];
        if (tn == 0 || targets[tn - 1] != 0) targets[tn++] = 0;
        for (int i = 0; i < rn; i++) if (req[i] > head) targets[tn++] = req[i];
    }

    int cur = head;
    for (int i = 0; i < tn; i++) {
        int to = targets[i];
        if (to == cur) continue;
        int dist = to > cur ? to - cur : cur - to;
        int served = 0;
        for (int r = 0; r < rn; r++) if (req[r] == to) served = 1;
        step_from[sn] = cur;
        step_to[sn] = to;
        step_dist[sn] = dist;
        step_served[sn] = served;
        sn++;
        ttl += dist;
        cur = to;
        path[pn++] = to;
        if (served) order[on++] = to;
    }
    /* If a request already sits at the initial head, it is served first.
       Steps skip zero-distance movement, so add that request to the order
       explicitly and keep the final count (on) correct. */
    if (sn == 0) {
        for (int r = 0; r < rn; r++) if (req[r] == head) order[on++] = req[r];
    } else {
        int at_head = 0;
        for (int r = 0; r < rn; r++) if (req[r] == head) at_head = 1;
        if (at_head) {
            for (int k = on; k > 0; k--) order[k] = order[k - 1];
            order[0] = head;
            on++;
        }
    }
    (void)path;
    (void)pn;

    printf("{\n");
    printf("  \"max_cylinder\": %d,\n", max_cyl);
    printf("  \"head\": %d,\n", head);
    printf("  \"direction\": \"%s\",\n", dir_up ? "up" : "down");
    printf("  \"requests\": [");
    for (int i = 0; i < rn; i++) printf("%d%s", req[i], i + 1 < rn ? "," : "");
    printf("],\n  \"steps\": [\n");
    for (int i = 0; i < sn; i++) {
        printf("    {\"step\": %d, \"from\": %d, \"to\": %d, \"distance\": %d, \"served_request\": %s}%s\n",
               i + 1, step_from[i], step_to[i], step_dist[i], step_served[i] ? "true" : "false",
               i + 1 < sn ? "," : "");
    }
    printf("  ],\n  \"service_order\": [");
    for (int i = 0; i < on; i++) printf("%d%s", order[i], i + 1 < on ? "," : "");
    printf("],\n  \"total_seek\": %d\n", ttl);
    printf("}\n");
    return 0;
}
