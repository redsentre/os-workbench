/*
 * Experiment 1 - Process creation and system calls
 * Demonstrates: fork(), pipe(), dup2(), execl(), waitpid(), getpid(),
 * getppid() and _exit().
 *
 * The parent creates a pipe, forks a child and waits. The child reports its
 * identifiers through the pipe, then replaces its program image with /bin/echo
 * using execl(). Its output is captured by the parent and returned as JSON so
 * that the browser can animate the real sequence of events.
 */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static void json_escape(const char *in, char *out, size_t cap) {
    size_t j = 0;
    for (size_t i = 0; in[i] && j + 2 < cap; i++) {
        unsigned char c = (unsigned char)in[i];
        if (c == '"' || c == '\\') {
            if (j + 2 >= cap) break;
            out[j++] = '\\';
            out[j++] = (char)c;
        } else if (c == '\n') {
            if (j + 2 >= cap) break;
            out[j++] = '\\';
            out[j++] = 'n';
        } else if (c == '\r') {
            /* skip carriage returns */
        } else if (c == '\t') {
            if (j + 2 >= cap) break;
            out[j++] = '\\';
            out[j++] = 't';
        } else if (c < 0x20) {
            if (j + 6 >= cap) break;
            j += (size_t)snprintf(out + j, cap - j, "\\u%04x", c);
        } else {
            out[j++] = (char)c;
        }
    }
    out[j] = '\0';
}

int main(void) {
    int pipefd[2];
    if (pipe(pipefd) != 0) {
        perror("pipe");
        return 1;
    }

    fflush(NULL);
    pid_t child = fork();
    if (child < 0) {
        perror("fork");
        return 1;
    }

    if (child == 0) {
        /* Child: send its identifiers through the pipe, then exec echo. */
        close(pipefd[0]);
        dup2(pipefd[1], STDOUT_FILENO);
        close(pipefd[1]);
        printf("child pid=%ld ppid=%ld\n", (long)getpid(), (long)getppid());
        fflush(stdout);
        execl("/bin/echo", "echo", "Hello from the exec() child process.", (char *)NULL);
        /* If execl returns, it failed. */
        _exit(127);
    }

    /* Parent: read everything the child writes, then wait for it. */
    close(pipefd[1]);
    char captured[1024];
    size_t used = 0;
    ssize_t n;
    while (used + 1 < sizeof(captured) &&
           (n = read(pipefd[0], captured + used, sizeof(captured) - 1 - used)) > 0) {
        used += (size_t)n;
    }
    captured[used] = '\0';
    close(pipefd[0]);

    int status = 0;
    pid_t waited = waitpid(child, &status, 0);
    int exit_code = WIFEXITED(status) ? WEXITSTATUS(status) : 1;

    long parent_pid = (long)getpid();
    long reported_child = 0, reported_parent = 0;
    char *line_end = strchr(captured, '\n');
    if (line_end) {
        sscanf(captured, "child pid=%ld ppid=%ld", &reported_child, &reported_parent);
    }
    char exec_output[1024];
    if (line_end) {
        snprintf(exec_output, sizeof(exec_output), "%s", line_end + 1);
    } else {
        exec_output[0] = '\0';
    }
    size_t elen = strlen(exec_output);
    while (elen > 0 && (exec_output[elen - 1] == '\n' || exec_output[elen - 1] == '\r')) {
        exec_output[--elen] = '\0';
    }
    if (reported_child == 0) reported_child = (long)child;

    char esc_out[2048];
    json_escape(exec_output, esc_out, sizeof(esc_out));

    printf("{\n");
    printf("  \"parent_pid\": %ld,\n", parent_pid);
    printf("  \"child_pid\": %ld,\n", reported_child);
    printf("  \"waited_pid\": %ld,\n", (long)waited);
    printf("  \"exit_status\": %d,\n", exit_code);
    printf("  \"exec_output\": \"%s\",\n", esc_out);
    printf("  \"syscalls\": [\"fork()\", \"exec()\", \"wait()\", \"getpid()\", \"getppid()\", \"exit()\"],\n");
    printf("  \"events\": [\n");
    printf("    {\"phase\": \"start\", \"actor\": \"Parent\", \"syscall\": \"getpid()\", \"title\": \"Program starts\", \"detail\": \"The shell launches the program. The OS creates a process with PID %ld.\"},\n", parent_pid);
    printf("    {\"phase\": \"fork\", \"actor\": \"Parent\", \"syscall\": \"fork()\", \"title\": \"Parent calls fork()\", \"detail\": \"fork() makes an exact copy of the parent. The parent receives the child PID (%ld); the child receives 0.\"},\n", reported_child);
    printf("    {\"phase\": \"child\", \"actor\": \"Child\", \"syscall\": \"getpid() / getppid()\", \"title\": \"Child process runs\", \"detail\": \"The child has its own PID (%ld). getppid() returns the parent PID (%ld). It writes its identifiers into the pipe.\"},\n", reported_child, reported_parent ? reported_parent : parent_pid);
    printf("    {\"phase\": \"exec\", \"actor\": \"Child\", \"syscall\": \"exec()\", \"title\": \"Child calls exec()\", \"detail\": \"execl() replaces the child's program image with /bin/echo. The PID stays the same, but the code and data are replaced.\"},\n");
    printf("    {\"phase\": \"wait\", \"actor\": \"Parent\", \"syscall\": \"wait()\", \"title\": \"Parent blocks in wait()\", \"detail\": \"The parent has no useful work until the child ends, so the OS puts it in a waiting state.\"},\n");
    printf("    {\"phase\": \"exit\", \"actor\": \"Child\", \"syscall\": \"exit()\", \"title\": \"Child terminates\", \"detail\": \"The echo program finishes. The child exits with status %d and the kernel releases its resources.\"},\n", exit_code);
    printf("    {\"phase\": \"resume\", \"actor\": \"Parent\", \"syscall\": \"wait() returns\", \"title\": \"Parent resumes\", \"detail\": \"wait() returns the child PID (%ld) and the exit status (%d). The parent prints the collected output and finishes.\"}\n", (long)waited, exit_code);
    printf("  ]\n");
    printf("}\n");
    return 0;
}
