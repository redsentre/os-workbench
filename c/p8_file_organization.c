/*
 * Experiment 8 - File organization: single-level and two-level directories
 * Input (stdin):
 *   single
 *   file_count
 *   file names ...
 *   query
 * OR
 *   two
 *   directory_count
 *   for each directory:
 *     directory_name
 *     file_count
 *     file names ...
 *   query        (dir/file, or just a file name to search every directory)
 * Output: JSON with the directory contents, lookup steps and result.
 */
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_DIRS 12
#define MAX_FILES 30
#define NAME_LEN 64

typedef struct {
    char name[NAME_LEN];
    char files[MAX_FILES][NAME_LEN];
    int file_count;
} Directory;

static Directory dirs[MAX_DIRS];
static int dir_count = 0;

static void json_escape(const char *in, char *out, size_t cap) {
    size_t j = 0;
    for (size_t i = 0; in[i] && j + 2 < cap; i++) {
        unsigned char c = (unsigned char)in[i];
        if (c == '"' || c == '\\') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = (char)c; }
        else if (c == '\n') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = 'n'; }
        else if (c == '\t') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = 't'; }
        else if (c < 0x20) { if (j + 6 >= cap) break; j += (size_t)snprintf(out + j, cap - j, "\\u%04x", c); }
        else out[j++] = (char)c;
    }
    out[j] = '\0';
}

static void trim(char *s) {
    size_t n = strlen(s);
    while (n > 0 && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t')) s[--n] = '\0';
    size_t start = 0;
    while (s[start] == ' ' || s[start] == '\t') start++;
    if (start > 0) memmove(s, s + start, strlen(s + start) + 1);
}

static int valid_name(const char *s) {
    if (s[0] == '\0' || strchr(s, '/') != NULL) return 0;
    for (size_t i = 0; s[i]; i++) {
        if (!(isalnum((unsigned char)s[i]) || s[i] == '.' || s[i] == '_' || s[i] == '-' || s[i] == ' ')) return 0;
    }
    return 1;
}

static int read_line(char *buf, int cap) {
    if (!fgets(buf, cap, stdin)) { buf[0] = '\0'; return 0; }
    trim(buf);
    return 1;
}

int main(void) {
    char mode[16];
    if (scanf("%15s", mode) != 1) return 1;
    int c;
    while ((c = getchar()) != '\n' && c != EOF) {}
    int two = strcmp(mode, "two") == 0;
    int single = strcmp(mode, "single") == 0;
    if (!(two || single)) {
        printf("{\"error\":\"Mode must be single or two.\"}\n");
        return 0;
    }

    char query[2 * NAME_LEN];
    char qdir[NAME_LEN] = "", qfile[NAME_LEN] = "";
    int found = 0, matched_dir = -1, matched_file = -1;
    int total_files = 0;
    char steps[128][220];
    int step_count = 0;

    if (single) {
        int n = 0;
        if (scanf("%d", &n) != 1 || n < 1 || n > MAX_FILES) {
            printf("{\"error\":\"Provide 1-%d files for the single-level directory.\"}\n", MAX_FILES);
            return 0;
        }
        while ((c = getchar()) != '\n' && c != EOF) {}
        dir_count = 1;
        snprintf(dirs[0].name, NAME_LEN, "root");
        dirs[0].file_count = 0;
        for (int i = 0; i < n; i++) {
            char line[NAME_LEN];
            read_line(line, sizeof(line));
            if (!valid_name(line)) {
                printf("{\"error\":\"File names may use letters, digits, spaces, dots, underscores and hyphens only.\"}\n");
                return 0;
            }
            for (int k = 0; k < i; k++) {
                if (strcmp(dirs[0].files[k], line) == 0) {
                    printf("{\"error\":\"Duplicate file name: %s.\"}\n", line);
                    return 0;
                }
            }
            snprintf(dirs[0].files[dirs[0].file_count++], NAME_LEN, "%s", line);
        }
        read_line(query, sizeof(query));
        if (query[0] == '\0') {
            printf("{\"error\":\"Enter a file name to search.\"}\n");
            return 0;
        }
        snprintf(steps[step_count++], 220, "Open the single root directory. It holds %d files.", n);
        for (int i = 0; i < n; i++) {
            snprintf(steps[step_count++], 220, "Compare '%.63s' with entry %d: '%.63s'.", query, i + 1, dirs[0].files[i]);
            if (strcmp(dirs[0].files[i], query) == 0) {
                found = 1;
                matched_dir = 0;
                matched_file = i;
                break;
            }
        }
        if (found) {
            snprintf(steps[step_count++], 220, "Match found. The full path is /%.63s.", query);
        } else {
            snprintf(steps[step_count++], 220, "No entry matches '%.63s'. The file is not in the directory.", query);
        }
        total_files = n;
    } else {
        int d = 0;
        if (scanf("%d", &d) != 1 || d < 1 || d > MAX_DIRS) {
            printf("{\"error\":\"Provide 1-%d directories for the two-level directory.\"}\n", MAX_DIRS);
            return 0;
        }
        while ((c = getchar()) != '\n' && c != EOF) {}
        dir_count = d;
        for (int i = 0; i < d; i++) {
            read_line(dirs[i].name, NAME_LEN);
            if (!valid_name(dirs[i].name)) {
                printf("{\"error\":\"Directory names may use letters, digits, spaces, dots, underscores and hyphens only.\"}\n");
                return 0;
            }
            for (int k = 0; k < i; k++) {
                if (strcmp(dirs[k].name, dirs[i].name) == 0) {
                    printf("{\"error\":\"Duplicate directory name: %s.\"}\n", dirs[i].name);
                    return 0;
                }
            }
            int nf = 0;
            if (scanf("%d", &nf) != 1 || nf < 0 || nf > MAX_FILES) {
                printf("{\"error\":\"Each directory may hold 0-%d files.\"}\n", MAX_FILES);
                return 0;
            }
            while ((c = getchar()) != '\n' && c != EOF) {}
            dirs[i].file_count = 0;
            for (int k = 0; k < nf; k++) {
                char line[NAME_LEN];
                read_line(line, sizeof(line));
                if (!valid_name(line)) {
                    printf("{\"error\":\"Invalid file name: '%s'.\"}\n", line);
                    return 0;
                }
                for (int q = 0; q < k; q++) {
                    if (strcmp(dirs[i].files[q], line) == 0) {
                        printf("{\"error\":\"Duplicate file name '%s' in directory '%s'.\"}\n", line, dirs[i].name);
                        return 0;
                    }
                }
                snprintf(dirs[i].files[dirs[i].file_count++], NAME_LEN, "%s", line);
                total_files++;
            }
        }
        read_line(query, sizeof(query));
        if (query[0] == '\0') {
            printf("{\"error\":\"Enter a file name or a path such as CSE/notes.txt.\"}\n");
            return 0;
        }
        char *slash = strchr(query, '/');
        if (slash) {
            size_t dl = (size_t)(slash - query);
            if (dl == 0 || dl >= NAME_LEN) {
                printf("{\"error\":\"Use a path of the form directory/file.\"}\n");
                return 0;
            }
            memcpy(qdir, query, dl);
            qdir[dl] = '\0';
            snprintf(qfile, NAME_LEN, "%.*s", NAME_LEN - 1, slash + 1);
            if (qfile[0] == '\0' || strchr(qfile, '/') != NULL) {
                printf("{\"error\":\"Use a path of the form directory/file.\"}\n");
                return 0;
            }
            int di = -1;
            snprintf(steps[step_count++], 220, "Read the root directory and look for the directory entry '%s'.", qdir);
            for (int i = 0; i < dir_count; i++) {
                snprintf(steps[step_count++], 220, "Compare with directory %d: '%s'.", i + 1, dirs[i].name);
                if (strcmp(dirs[i].name, qdir) == 0) { di = i; break; }
            }
            if (di == -1) {
                snprintf(steps[step_count++], 220, "Directory '%s' does not exist in the root.", qdir);
            } else {
                snprintf(steps[step_count++], 220, "Directory '%s' found. Open it and read its file list (%d files).", dirs[di].name, dirs[di].file_count);
                for (int k = 0; k < dirs[di].file_count; k++) {
                    snprintf(steps[step_count++], 220, "Compare '%s' with entry %d: '%s'.", qfile, k + 1, dirs[di].files[k]);
                    if (strcmp(dirs[di].files[k], qfile) == 0) {
                        found = 1;
                        matched_dir = di;
                        matched_file = k;
                        break;
                    }
                }
                if (found) snprintf(steps[step_count++], 220, "Match found. The full path is /%s/%s.", dirs[di].name, qfile);
                else snprintf(steps[step_count++], 220, "No file named '%s' exists in directory '%s'.", qfile, dirs[di].name);
            }
        } else {
            snprintf(qfile, NAME_LEN, "%.*s", NAME_LEN - 1, query);
            snprintf(steps[step_count++], 220, "No directory is named in the query, so search each directory in the root for '%s'.", qfile);
            for (int i = 0; i < dir_count && !found; i++) {
                snprintf(steps[step_count++], 220, "Open directory '%.32s' (%d files).", dirs[i].name, dirs[i].file_count);
                for (int k = 0; k < dirs[i].file_count; k++) {
                    if (strcmp(dirs[i].files[k], qfile) == 0) {
                        found = 1;
                        matched_dir = i;
                        matched_file = k;
                        snprintf(steps[step_count++], 220, "Match found in '%.32s' at entry %d. The full path is /%.32s/%.32s.", dirs[i].name, k + 1, dirs[i].name, qfile);
                        break;
                    }
                }
            }
            if (!found) snprintf(steps[step_count++], 220, "No directory contains a file named '%s'.", qfile);
        }
    }

    printf("{\n");
    printf("  \"mode\": \"%s\",\n", two ? "two" : "single");
    printf("  \"query\": \"");
    { char esc[256]; json_escape(query, esc, sizeof(esc)); printf("%s", esc); }
    printf("\",\n");
    printf("  \"found\": %s,\n", found ? "true" : "false");
    printf("  \"matched_dir\": %d,\n", matched_dir);
    printf("  \"matched_file\": %d,\n", matched_file);
    if (found) {
        char esc[256];
        char path[2 * NAME_LEN + 4];
        if (two) snprintf(path, sizeof(path), "/%s/%s", dirs[matched_dir].name, dirs[matched_dir].files[matched_file]);
        else snprintf(path, sizeof(path), "/%s", dirs[matched_dir].files[matched_file]);
        json_escape(path, esc, sizeof(esc));
        printf("  \"path\": \"%s\",\n", esc);
    } else {
        printf("  \"path\": \"\",\n");
    }
    printf("  \"total_files\": %d,\n", total_files);
    printf("  \"directories\": [\n");
    for (int i = 0; i < dir_count; i++) {
        char esc[NAME_LEN * 2];
        printf("    {\"name\": \"");
        json_escape(dirs[i].name, esc, sizeof(esc));
        printf("%s\", \"files\": [", esc);
        for (int k = 0; k < dirs[i].file_count; k++) {
            json_escape(dirs[i].files[k], esc, sizeof(esc));
            printf("\"%s\"%s", esc, k + 1 < dirs[i].file_count ? ", " : "");
        }
        printf("]}%s\n", i + 1 < dir_count ? "," : "");
    }
    printf("  ],\n  \"lookup_steps\": [\n");
    for (int i = 0; i < step_count; i++) {
        char esc[512];
        json_escape(steps[i], esc, sizeof(esc));
        printf("    \"%s\"%s\n", esc, i + 1 < step_count ? "," : "");
    }
    printf("  ]\n");
    printf("}\n");
    return 0;
}
