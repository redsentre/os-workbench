/*
 * Experiment 9 - Linked file allocation
 * Each file is stored as a chain of disk blocks. The directory entry stores
 * the first block; each block stores a pointer to the next block in the chain.
 *
 * Input (stdin):
 *   total_blocks
 *   file_count
 *   name length   (file_count lines)
 * Output: JSON disk map and linked chains.
 */
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <stdio.h>
#include <string.h>

#define MAX_BLOCKS 64
#define MAX_FILES 12
#define NAME_LEN 32

static void json_escape(const char *in, char *out, size_t cap) {
    size_t j = 0;
    for (size_t i = 0; in[i] && j + 2 < cap; i++) {
        unsigned char c = (unsigned char)in[i];
        if (c == '"' || c == '\\') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = (char)c; }
        else if (c < 0x20) continue;
        else out[j++] = (char)c;
    }
    out[j] = '\0';
}

static int valid_name(const char *s) {
    if (s[0] == '\0') return 0;
    for (size_t i = 0; s[i]; i++) {
        if (!(isalnum((unsigned char)s[i]) || s[i] == '.' || s[i] == '_' || s[i] == '-')) return 0;
    }
    return 1;
}

int main(void) {
    int total = 0, nf = 0;
    if (scanf("%d", &total) != 1 || total < 4 || total > MAX_BLOCKS) {
        printf("{\"error\":\"Disk size must be between 4 and %d blocks.\"}\n", MAX_BLOCKS);
        return 0;
    }
    if (scanf("%d", &nf) != 1 || nf < 1 || nf > MAX_FILES) {
        printf("{\"error\":\"Provide between 1 and %d files.\"}\n", MAX_FILES);
        return 0;
    }

    char names[MAX_FILES][NAME_LEN];
    int lengths[MAX_FILES];
    int file_blocks[MAX_FILES][MAX_BLOCKS];
    int file_start[MAX_FILES];
    int allocated[MAX_FILES];
    int owner[MAX_BLOCKS];
    int next_block[MAX_BLOCKS];
    for (int b = 0; b < total; b++) { owner[b] = -1; next_block[b] = -1; }
    for (int f = 0; f < nf; f++) { file_start[f] = -1; allocated[f] = 0; lengths[f] = 0; }

    for (int f = 0; f < nf; f++) {
        if (scanf("%31s %d", names[f], &lengths[f]) != 2) {
            printf("{\"error\":\"Each file needs a name and a positive block count.\"}\n");
            return 0;
        }
        if (!valid_name(names[f])) {
            printf("{\"error\":\"File names may use letters, digits, dots, underscores and hyphens only.\"}\n");
            return 0;
        }
        for (int k = 0; k < f; k++) {
            if (strcmp(names[k], names[f]) == 0) {
                printf("{\"error\":\"Duplicate file name: %s.\"}\n", names[f]);
                return 0;
            }
        }
        if (lengths[f] < 1 || lengths[f] > MAX_BLOCKS) {
            printf("{\"error\":\"File length must be between 1 and %d blocks.\"}\n", MAX_BLOCKS);
            return 0;
        }
    }

    for (int f = 0; f < nf; f++) {
        int need = lengths[f];
        int avail = 0;
        for (int b = 0; b < total; b++) if (owner[b] == -1) avail++;
        if (avail < need) continue; /* not enough free blocks: leave file unallocated */
        int count = 0;
        for (int b = 0; b < total && count < need; b++) {
            if (owner[b] == -1) {
                owner[b] = f;
                file_blocks[f][count++] = b;
            }
        }
        file_start[f] = file_blocks[f][0];
        allocated[f] = 1;
        for (int k = 0; k < count - 1; k++) next_block[file_blocks[f][k]] = file_blocks[f][k + 1];
        next_block[file_blocks[f][count - 1]] = -1; /* end-of-file marker */
    }

    int used = 0;
    for (int b = 0; b < total; b++) if (owner[b] != -1) used++;

    printf("{\n");
    printf("  \"total_blocks\": %d,\n", total);
    printf("  \"used_blocks\": %d,\n", used);
    printf("  \"free_blocks\": %d,\n", total - used);
    printf("  \"blocks\": [\n");
    for (int b = 0; b < total; b++) {
        char esc[NAME_LEN * 2];
        if (owner[b] == -1) {
            printf("    {\"index\": %d, \"status\": \"free\", \"file\": null, \"file_index\": -1, \"next\": null}%s\n", b, b + 1 < total ? "," : "");
        } else {
            json_escape(names[owner[b]], esc, sizeof(esc));
            printf("    {\"index\": %d, \"status\": \"used\", \"file\": \"%s\", \"file_index\": %d, \"next\": ", b, esc, owner[b]);
            if (next_block[b] == -1) printf("null"); else printf("%d", next_block[b]);
            printf("}%s\n", b + 1 < total ? "," : "");
        }
    }
    printf("  ],\n  \"files\": [\n");
    for (int f = 0; f < nf; f++) {
        char esc[NAME_LEN * 2];
        json_escape(names[f], esc, sizeof(esc));
        printf("    {\"name\": \"%s\", \"length\": %d, \"allocated\": %s, \"start\": ", esc, lengths[f], allocated[f] ? "true" : "false");
        if (allocated[f]) printf("%d, \"blocks\": [", file_start[f]); else printf("null, \"blocks\": [");
        if (allocated[f]) {
            for (int k = 0; k < lengths[f]; k++) printf("%d%s", file_blocks[f][k], k + 1 < lengths[f] ? "," : "");
        }
        printf("]}%s\n", f + 1 < nf ? "," : "");
    }
    printf("  ],\n  \"unallocated\": [");
    {
        int first = 1;
        for (int f = 0; f < nf; f++) {
            if (!allocated[f]) {
                char esc[NAME_LEN * 2];
                json_escape(names[f], esc, sizeof(esc));
                printf("%s\"%s\"", first ? "" : ",", esc);
                first = 0;
            }
        }
    }
    printf("]\n}\n");
    return 0;
}
