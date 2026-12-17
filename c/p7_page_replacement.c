/*
 * Experiment 7 - Page replacement algorithms: FIFO and LRU
 * Input (stdin):
 *   mode fifo|lru
 *   frame_count
 *   reference_count
 *   page_1 page_2 ... page_n
 * Output: JSON with one step per memory reference.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <string.h>

#define MAX_F 16
#define MAX_R 64

static int frames[MAX_F];
static int last_used[MAX_F];

int main(void) {
    char mode[16];
    int f, n, refs[MAX_R];
    if (scanf("%15s", mode) != 1) return 1;
    int fifo = strcmp(mode, "fifo") == 0;
    int lru = strcmp(mode, "lru") == 0;
    if (!(fifo || lru)) {
        printf("{\"error\":\"Algorithm must be fifo or lru.\"}\n");
        return 0;
    }
    if (scanf("%d", &f) != 1 || f < 1 || f > MAX_F) {
        printf("{\"error\":\"Use 1-%d frames.\"}\n", MAX_F);
        return 0;
    }
    if (scanf("%d", &n) != 1 || n < 1 || n > MAX_R) {
        printf("{\"error\":\"Provide 1-%d page references.\"}\n", MAX_R);
        return 0;
    }
    for (int i = 0; i < n; i++) {
        if (scanf("%d", &refs[i]) != 1 || refs[i] < 0 || refs[i] > 999) {
            printf("{\"error\":\"Page numbers must be whole numbers from 0 to 999.\"}\n");
            return 0;
        }
    }

    for (int i = 0; i < MAX_F; i++) { frames[i] = -1; last_used[i] = -1; }
    int count = 0, pointer = 0, faults = 0, hits = 0;

    printf("{\n");
    printf("  \"algorithm\": \"%s\",\n", fifo ? "FIFO" : "LRU");
    printf("  \"mode\": \"%s\",\n", mode);
    printf("  \"frame_count\": %d,\n", f);
    printf("  \"reference_count\": %d,\n", n);
    printf("  \"references\": [");
    for (int i = 0; i < n; i++) printf("%d%s", refs[i], i + 1 < n ? "," : "");
    printf("],\n  \"steps\": [\n");

    for (int t = 0; t < n; t++) {
        int page = refs[t];
        int slot = -1;
        for (int i = 0; i < f; i++) if (frames[i] == page) { slot = i; break; }

        int hit = slot != -1;
        int evicted = -1;
        int target = -1;
        char note[160];

        if (hit) {
            hits++;
            target = slot;
            if (lru) last_used[slot] = t;
            snprintf(note, sizeof(note), "Hit: page %d is already in frame %d.", page, slot);
        } else {
            faults++;
            if (fifo) {
                if (count < f) {
                    target = count;
                    count++;
                } else {
                    target = pointer;
                    evicted = frames[target];
                    pointer = (pointer + 1) % f;
                }
            } else { /* LRU */
                if (count < f) {
                    target = count;
                    count++;
                } else {
                    int oldest = 0;
                    for (int i = 1; i < f; i++) {
                        if (last_used[i] < last_used[oldest]) oldest = i;
                    }
                    target = oldest;
                    evicted = frames[target];
                }
                last_used[target] = t;
            }
            frames[target] = page;
            if (evicted != -1) {
                snprintf(note, sizeof(note), "Miss: page %d replaces page %d in frame %d.", page, evicted, target);
            } else {
                snprintf(note, sizeof(note), "Miss: page %d is loaded into free frame %d.", page, target);
            }
        }

        printf("    {\"index\": %d, \"page\": %d, \"hit\": %s, \"slot\": %d, \"evicted\": ",
               t + 1, page, hit ? "true" : "false", target);
        if (evicted == -1) printf("null"); else printf("%d", evicted);
        printf(", \"faults\": %d, \"hits\": %d, \"note\": \"%s\", \"frames\": [", faults, hits, note);
        for (int i = 0; i < f; i++) {
            if (frames[i] == -1) printf("null");
            else printf("%d", frames[i]);
            if (i + 1 < f) printf(",");
        }
        printf("]}%s\n", t + 1 < n ? "," : "");
    }

    printf("  ],\n");
    printf("  \"faults\": %d,\n", faults);
    printf("  \"hits\": %d,\n", hits);
    printf("  \"hit_ratio\": %.4f,\n", (double)hits / n);
    printf("  \"fault_rate\": %.4f\n", (double)faults / n);
    printf("}\n");
    return 0;
}
