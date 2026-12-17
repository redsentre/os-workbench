/*
 * Experiment 5 - Banker's Algorithm for deadlock avoidance
 * Input (stdin):
 *   n m
 *   allocation matrix   (n lines, m integers each)
 *   max matrix          (n lines, m integers each)
 *   available vector    (m integers)
 * Output: JSON with the need matrix, safety sequence and each work-vector step.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <string.h>

#define MAX_P 20
#define MAX_R 10

static int alloc[MAX_P][MAX_R], maxm[MAX_P][MAX_R], need[MAX_P][MAX_R];
static int avail[MAX_R], work[MAX_R], finish[MAX_P];
static int seq[MAX_P], step_proc[MAX_P];
static int work_before[MAX_P][MAX_R], work_after[MAX_P][MAX_R];

int main(void) {
    int n, m;
    if (scanf("%d %d", &n, &m) != 2 || n < 1 || n > MAX_P || m < 1 || m > MAX_R) {
        printf("{\"error\":\"Use 1-%d processes and 1-%d resource types.\"}\n", MAX_P, MAX_R);
        return 0;
    }
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (scanf("%d", &alloc[i][j]) != 1 || alloc[i][j] < 0 || alloc[i][j] > 999) {
                printf("{\"error\":\"Allocation values must be whole numbers from 0 to 999.\"}\n");
                return 0;
            }
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (scanf("%d", &maxm[i][j]) != 1 || maxm[i][j] < 0 || maxm[i][j] > 999) {
                printf("{\"error\":\"Maximum values must be whole numbers from 0 to 999.\"}\n");
                return 0;
            }
    for (int j = 0; j < m; j++)
        if (scanf("%d", &avail[j]) != 1 || avail[j] < 0 || avail[j] > 9999) {
            printf("{\"error\":\"Available resources must be whole numbers from 0 to 9999.\"}\n");
            return 0;
        }

    for (int i = 0; i < n; i++) {
        for (int j = 0; j < m; j++) {
            if (maxm[i][j] < alloc[i][j]) {
                printf("{\"error\":\"For process P%d, maximum demand is less than its current allocation in resource R%d.\"}\n", i + 1, j + 1);
                return 0;
            }
            need[i][j] = maxm[i][j] - alloc[i][j];
        }
    }

    int total[MAX_R];
    for (int j = 0; j < m; j++) {
        total[j] = avail[j];
        for (int i = 0; i < n; i++) total[j] += alloc[i][j];
        work[j] = avail[j];
    }
    for (int i = 0; i < n; i++) finish[i] = 0;

    int count = 0;
    while (count < n) {
        int found = -1;
        for (int i = 0; i < n; i++) {
            if (finish[i]) continue;
            int ok = 1;
            for (int j = 0; j < m; j++) {
                if (need[i][j] > work[j]) { ok = 0; break; }
            }
            if (ok) { found = i; break; }
        }
        if (found == -1) break;
        step_proc[count] = found;
        for (int j = 0; j < m; j++) {
            work_before[count][j] = work[j];
            work[j] += alloc[found][j];
            work_after[count][j] = work[j];
        }
        seq[count] = found;
        finish[found] = 1;
        count++;
    }

    int safe = (count == n);
    printf("{\n");
    printf("  \"processes\": %d,\n", n);
    printf("  \"resources\": %d,\n", m);
    printf("  \"safe\": %s,\n", safe ? "true" : "false");
    printf("  \"available\": [");
    for (int j = 0; j < m; j++) printf("%d%s", avail[j], j + 1 < m ? "," : "");
    printf("],\n  \"total_resources\": [");
    for (int j = 0; j < m; j++) printf("%d%s", total[j], j + 1 < m ? "," : "");
    printf("],\n  \"allocation\": [");
    for (int i = 0; i < n; i++) {
        printf("[");
        for (int j = 0; j < m; j++) printf("%d%s", alloc[i][j], j + 1 < m ? "," : "");
        printf("]%s", i + 1 < n ? "," : "");
    }
    printf("],\n  \"max\": [");
    for (int i = 0; i < n; i++) {
        printf("[");
        for (int j = 0; j < m; j++) printf("%d%s", maxm[i][j], j + 1 < m ? "," : "");
        printf("]%s", i + 1 < n ? "," : "");
    }
    printf("],\n  \"need\": [");
    for (int i = 0; i < n; i++) {
        printf("[");
        for (int j = 0; j < m; j++) printf("%d%s", need[i][j], j + 1 < m ? "," : "");
        printf("]%s", i + 1 < n ? "," : "");
    }
    printf("],\n  \"sequence\": [");
    for (int k = 0; k < count; k++) printf("%d%s", seq[k], k + 1 < count ? "," : "");
    printf("],\n  \"steps\": [\n");
    for (int k = 0; k < count; k++) {
        int i = step_proc[k];
        printf("    {\"step\": %d, \"process\": %d, \"id\": \"P%d\", \"need\": [", k + 1, i, i + 1);
        for (int j = 0; j < m; j++) printf("%d%s", need[i][j], j + 1 < m ? "," : "");
        printf("], \"work_before\": [");
        for (int j = 0; j < m; j++) printf("%d%s", work_before[k][j], j + 1 < m ? "," : "");
        printf("], \"allocated\": [");
        for (int j = 0; j < m; j++) printf("%d%s", alloc[i][j], j + 1 < m ? "," : "");
        printf("], \"work_after\": [");
        for (int j = 0; j < m; j++) printf("%d%s", work_after[k][j], j + 1 < m ? "," : "");
        printf("]}%s\n", k + 1 < count ? "," : "");
    }
    printf("  ],\n  \"unfinished\": [");
    int first = 1;
    for (int i = 0; i < n; i++) {
        if (!finish[i]) {
            printf("%s\"P%d\"", first ? "" : ",", i + 1);
            first = 0;
        }
    }
    printf("]\n}\n");
    return 0;
}
