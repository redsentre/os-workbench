/*
 * Experiment 4 - Inter-process communication with a named pipe (FIFO)
 * APIs: mkfifo(), open(), write(), read(), close(), unlink(), fork(), waitpid().
 *
 * Input (stdin):
 *   n
 *   message 1
 *   ...
 *   message n
 * The parent forks a writer child. The child opens the FIFO for writing and
 * sends the messages. The parent opens the same FIFO for reading and collects
 * them until end-of-file. Both sides are separate processes.
 */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#define MAX_MSGS 20
#define MSG_LEN 200

static void json_escape(const char *in, char *out, size_t cap) {
    size_t j = 0;
    for (size_t i = 0; in[i] && j + 2 < cap; i++) {
        unsigned char c = (unsigned char)in[i];
        if (c == '"' || c == '\\') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = (char)c; }
        else if (c == '\n') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = 'n'; }
        else if (c == '\t') { if (j + 2 >= cap) break; out[j++] = '\\'; out[j++] = 't'; }
        else if (c == '\r') continue;
        else if (c < 0x20) { if (j + 6 >= cap) break; j += (size_t)snprintf(out + j, cap - j, "\\u%04x", c); }
        else out[j++] = (char)c;
    }
    out[j] = '\0';
}

static void trim(char *s) {
    size_t n = strlen(s);
    while (n > 0 && (s[n - 1] == '\n' || s[n - 1] == '\r')) s[--n] = '\0';
}

static int write_all(int fd, const char *buf, size_t len) {
    size_t done = 0;
    while (done < len) {
        ssize_t w = write(fd, buf + done, len - done);
        if (w < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        done += (size_t)w;
    }
    return 0;
}

int main(void) {
    int n = 0;
    if (scanf("%d", &n) != 1 || n < 1 || n > MAX_MSGS) {
        printf("{\"error\":\"Provide between 1 and %d messages.\"}\n", MAX_MSGS);
        return 0;
    }
    int c;
    while ((c = getchar()) != '\n' && c != EOF) {}

    char messages[MAX_MSGS][MSG_LEN];
    for (int i = 0; i < n; i++) {
        if (!fgets(messages[i], MSG_LEN, stdin)) messages[i][0] = '\0';
        trim(messages[i]);
        if (messages[i][0] == '\0') {
            printf("{\"error\":\"Message %d is empty.\"}\n", i + 1);
            return 0;
        }
    }

    char path[128];
    snprintf(path, sizeof(path), "/tmp/osw_fifo_%ld", (long)getpid());
    unlink(path);
    if (mkfifo(path, 0660) != 0) {
        printf("{\"error\":\"mkfifo() failed: %s\"}\n", strerror(errno));
        return 0;
    }

    fflush(NULL);
    pid_t writer = fork();
    if (writer < 0) {
        printf("{\"error\":\"fork() failed.\"}\n");
        unlink(path);
        return 0;
    }

    if (writer == 0) {
        /* Writer process: open the FIFO for writing and send each line. */
        int fd = open(path, O_WRONLY);
        if (fd < 0) _exit(2);
        for (int i = 0; i < n; i++) {
            size_t len = strlen(messages[i]);
            if (write_all(fd, messages[i], len) != 0 ||
                write_all(fd, "\n", 1) != 0) {
                close(fd);
                _exit(3);
            }
        }
        close(fd);
        _exit(0);
    }

    /* Reader process (parent): open the FIFO for reading and read until EOF. */
    int fd = open(path, O_RDONLY);
    if (fd < 0) {
        printf("{\"error\":\"open() failed: %s\"}\n", strerror(errno));
        waitpid(writer, NULL, 0);
        unlink(path);
        return 0;
    }
    char collected[8192];
    size_t used = 0;
    ssize_t r;
    while (used + 1 < sizeof(collected) &&
           (r = read(fd, collected + used, sizeof(collected) - 1 - used)) > 0) {
        used += (size_t)r;
    }
    collected[used] = '\0';
    close(fd);

    int status = 0;
    waitpid(writer, &status, 0);
    int writer_ok = WIFEXITED(status) && WEXITSTATUS(status) == 0;
    unlink(path);

    /* Split collected bytes into received lines. */
    char received[MAX_MSGS][MSG_LEN];
    int rcount = 0;
    char *start = collected;
    while (*start && rcount < MAX_MSGS) {
        char *nl = strchr(start, '\n');
        size_t len;
        if (nl) { len = (size_t)(nl - start); }
        else { len = strlen(start); }
        if (len >= MSG_LEN) len = MSG_LEN - 1;
        memcpy(received[rcount], start, len);
        received[rcount][len] = '\0';
        /* Strip a trailing carriage return if present. */
        if (len > 0 && received[rcount][len - 1] == '\r') received[rcount][len - 1] = '\0';
        rcount++;
        if (!nl) break;
        start = nl + 1;
    }

    int matched = (rcount == n);
    if (matched) {
        for (int i = 0; i < n; i++) {
            if (strcmp(messages[i], received[i]) != 0) { matched = 0; break; }
        }
    }

    printf("{\n");
    printf("  \"fifo_path\": \"%s\",\n", path);
    printf("  \"writer_pid\": %ld,\n", (long)writer);
    printf("  \"reader_pid\": %ld,\n", (long)getpid());
    printf("  \"writer_exit_status\": %d,\n", WIFEXITED(status) ? WEXITSTATUS(status) : -1);
    printf("  \"bytes_written\": %zu,\n", used);
    printf("  \"bytes_read\": %zu,\n", used);
    printf("  \"matched\": %s,\n", (matched && writer_ok) ? "true" : "false");
    printf("  \"messages_sent\": [\n");
    for (int i = 0; i < n; i++) {
        char esc[MSG_LEN * 2];
        json_escape(messages[i], esc, sizeof(esc));
        printf("    {\"index\": %d, \"text\": \"%s\", \"bytes\": %zu}%s\n", i + 1, esc, strlen(messages[i]) + 1, i + 1 < n ? "," : "");
    }
    printf("  ],\n");
    printf("  \"messages_received\": [\n");
    for (int i = 0; i < rcount; i++) {
        char esc[MSG_LEN * 2];
        json_escape(received[i], esc, sizeof(esc));
        printf("    {\"index\": %d, \"text\": \"%s\", \"bytes\": %zu}%s\n", i + 1, esc, strlen(received[i]) + 1, i + 1 < rcount ? "," : "");
    }
    printf("  ]\n");
    printf("}\n");
    return 0;
}
