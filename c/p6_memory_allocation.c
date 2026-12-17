/*
 * Experiment 6 - Contiguous memory allocation
 * Algorithms: first fit, best fit, worst fit.
 * Input (stdin):
 *   mode first|best|worst
 *   nb  block_1 block_2 ... block_nb
 *   np  process_1 process_2 ... process_np
 * Output: JSON allocation table and final block state.
 * A block may hold more than one process while free space remains in it.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <string.h>

#define MAX_B 32
#define MAX_P 32

int main(void) {
    char mode[16];
    int nb, np;
    int bsize[MAX_B], brem[MAX_B], owner[MAX_B];
    int psize[MAX_P], pblock[MAX_P];

    if (scanf("%15s", mode) != 1) return 1;
    int best = strcmp(mode, "best") == 0;
    int worst = strcmp(mode, "worst") == 0;
    int first = strcmp(mode, "first") == 0;
    if (!(best || worst || first)) {
        printf("{\"error\":\"Algorithm must be first, best or worst.\"}\n");
        return 0;
    }
    if (scanf("%d", &nb) != 1 || nb < 1 || nb > MAX_B) {
        printf("{\"error\":\"Use 1-%d memory blocks.\"}\n", MAX_B);
        return 0;
    }
    for (int i = 0; i < nb; i++) {
        if (scanf("%d", &bsize[i]) != 1 || bsize[i] < 1 || bsize[i] > 100000) {
            printf("{\"error\":\"Block sizes must be whole numbers from 1 to 100000.\"}\n");
            return 0;
        }
        brem[i] = bsize[i];
        owner[i] = -1;
    }
    if (scanf("%d", &np) != 1 || np < 1 || np > MAX_P) {
        printf("{\"error\":\"Use 1-%d processes.\"}\n", MAX_P);
        return 0;
    }
    for (int i = 0; i < np; i++) {
        if (scanf("%d", &psize[i]) != 1 || psize[i] < 1 || psize[i] > 100000) {
            printf("{\"error\":\"Process sizes must be whole numbers from 1 to 100000.\"}\n");
            return 0;
        }
        pblock[i] = -1;
    }

    for (int p = 0; p < np; p++) {
        int chosen = -1;
        if (first) {
            for (int i = 0; i < nb; i++) {
                if (brem[i] >= psize[p]) { chosen = i; break; }
            }
        } else if (best) {
            for (int i = 0; i < nb; i++) {
                if (brem[i] >= psize[p] && (chosen == -1 || brem[i] < brem[chosen])) chosen = i;
            }
        } else {
            for (int i = 0; i < nb; i++) {
                if (brem[i] >= psize[p] && (chosen == -1 || brem[i] > brem[chosen])) chosen = i;
            }
        }
        if (chosen != -1) {
            brem[chosen] -= psize[p];
            pblock[p] = chosen;
            if (owner[chosen] == -1) owner[chosen] = p;
        }
    }

    int total_mem = 0, used_mem = 0, frag = 0, allocated_count = 0, unallocated_count = 0;
    for (int i = 0; i < nb; i++) total_mem += bsize[i];
    for (int p = 0; p < np; p++) {
        if (pblock[p] != -1) { used_mem += psize[p]; allocated_count++; }
        else unallocated_count++;
    }
    for (int i = 0; i < nb; i++) if (owner[i] != -1) frag += brem[i]; /* only touched blocks */

    const char *label = first ? "First Fit" : (best ? "Best Fit" : "Worst Fit");
    printf("{\n");
    printf("  \"algorithm\": \"%s\",\n", label);
    printf("  \"mode\": \"%s\",\n", mode);
    printf("  \"blocks\": [\n");
    for (int i = 0; i < nb; i++) {
        printf("    {\"id\": %d, \"size\": %d, \"remaining\": %d, \"used\": %d}%s\n",
               i + 1, bsize[i], brem[i], bsize[i] - brem[i], i + 1 < nb ? "," : "");
    }
    printf("  ],\n  \"processes\": [\n");
    for (int p = 0; p < np; p++) {
        int allocated = pblock[p] != -1;
        printf("    {\"id\": \"P%d\", \"size\": %d, \"block\": %d, \"allocated\": %s, \"remaining_in_block\": %d}%s\n",
               p + 1, psize[p], allocated ? pblock[p] : -1, allocated ? "true" : "false",
               allocated ? brem[pblock[p]] : 0, p + 1 < np ? "," : "");
    }
    printf("  ],\n");
    printf("  \"total_memory\": %d,\n", total_mem);
    printf("  \"used_memory\": %d,\n", used_mem);
    printf("  \"free_memory\": %d,\n", total_mem - used_mem);
    printf("  \"internal_fragmentation\": %d,\n", frag);
    printf("  \"allocated_count\": %d,\n", allocated_count);
    printf("  \"unallocated\": [");
    {
        int first_out = 1;
        for (int p = 0; p < np; p++) {
            if (pblock[p] == -1) {
                printf("%s\"P%d\"", first_out ? "" : ",", p + 1);
                first_out = 0;
            }
        }
    }
    printf("]\n}\n");
    return 0;
}
