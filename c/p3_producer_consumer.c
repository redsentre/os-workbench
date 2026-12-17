/*
 * Experiment 3 - Producer-Consumer problem using POSIX threads and semaphores
 * Semaphores: empty (free slots), full (available items), mutex (critical section).
 *
 * Input (stdin): capacity items producer_delay_ms consumer_delay_ms
 * Output: JSON event trace recorded by the real threads.
 */
#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <semaphore.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define MAX_CAP 16
#define MAX_ITEMS 64
#define MAX_EVENTS 1024

typedef struct {
    int seq;
    char type[12];     /* produce, consume, wait */
    char actor[12];    /* Producer, Consumer */
    int item;
    int slot;
    int buffer[MAX_CAP];
    int count;
    int empty;
    int full;
    int mutex;
    char message[180];
} Event;

static int cap, total_items, prod_delay, cons_delay;
static int buffer[MAX_CAP];
static int in_pos = 0, out_pos = 0, item_count = 0;
static int next_item = 1;
static sem_t sem_empty, sem_full, sem_mutex;
static pthread_mutex_t log_lock = PTHREAD_MUTEX_INITIALIZER;
static Event events[MAX_EVENTS];
static int event_count = 0;

static void delay_ms(int ms) {
    if (ms <= 0) return;
    struct timespec ts;
    ts.tv_sec = ms / 1000;
    ts.tv_nsec = (long)(ms % 1000) * 1000000L;
    nanosleep(&ts, NULL);
}

static void copy_buffer(Event *e) {
    for (int i = 0; i < cap; i++) e->buffer[i] = buffer[i];
    for (int i = cap; i < MAX_CAP; i++) e->buffer[i] = 0;
}

static void add_wait_event(const char *actor, const char *sem_name) {
    Event e;
    memset(&e, 0, sizeof(e));
    strcpy(e.type, "wait");
    snprintf(e.actor, sizeof(e.actor), "%s", actor);
    e.item = 0;
    e.slot = -1;
    /* Snapshot while holding the buffer mutex so the buffer is consistent. */
    sem_wait(&sem_mutex);
    copy_buffer(&e);
    e.count = item_count;
    e.empty = cap - item_count;
    e.full = item_count;
    e.mutex = 1;
    if (strcmp(sem_name, "EMPTY") == 0) {
        snprintf(e.message, sizeof(e.message), "Producer is blocked: the buffer is full (EMPTY = 0).");
    } else {
        snprintf(e.message, sizeof(e.message), "Consumer is blocked: no item is ready (FULL = 0).");
    }
    sem_post(&sem_mutex);
    pthread_mutex_lock(&log_lock);
    e.seq = ++event_count;
    if (event_count <= MAX_EVENTS) events[event_count - 1] = e;
    pthread_mutex_unlock(&log_lock);
}

static void *producer(void *arg) {
    (void)arg;
    while (1) {
        pthread_mutex_lock(&log_lock);
        int item;
        if (next_item <= total_items) item = next_item++;
        else item = -1;
        pthread_mutex_unlock(&log_lock);
        if (item == -1) break;

        /* Non-blocking probe lets us record a real wait only when the slot is busy. */
        if (sem_trywait(&sem_empty) != 0) {
            add_wait_event("Producer", "EMPTY");
            sem_wait(&sem_empty);
        }
        sem_wait(&sem_mutex);
        buffer[in_pos] = item;
        int slot = in_pos;
        in_pos = (in_pos + 1) % cap;
        item_count++;
        Event e;
        memset(&e, 0, sizeof(e));
        strcpy(e.type, "produce");
        strcpy(e.actor, "Producer");
        e.item = item;
        e.slot = slot;
        copy_buffer(&e);
        e.count = item_count;
        e.empty = cap - item_count;
        e.full = item_count;
        e.mutex = 1;
        snprintf(e.message, sizeof(e.message), "Produced item %d into slot %d.", item, slot);
        pthread_mutex_lock(&log_lock);
        e.seq = ++event_count;
        if (event_count <= MAX_EVENTS) events[event_count - 1] = e;
        pthread_mutex_unlock(&log_lock);
        sem_post(&sem_mutex);
        sem_post(&sem_full);

        delay_ms(prod_delay);
    }
    return NULL;
}

static void *consumer(void *arg) {
    (void)arg;
    for (int i = 0; i < total_items; i++) {
        if (sem_trywait(&sem_full) != 0) {
            add_wait_event("Consumer", "FULL");
            sem_wait(&sem_full);
        }
        sem_wait(&sem_mutex);
        int item = buffer[out_pos];
        int slot = out_pos;
        buffer[out_pos] = 0;
        out_pos = (out_pos + 1) % cap;
        item_count--;
        Event e;
        memset(&e, 0, sizeof(e));
        strcpy(e.type, "consume");
        strcpy(e.actor, "Consumer");
        e.item = item;
        e.slot = slot;
        copy_buffer(&e);
        e.count = item_count;
        e.empty = cap - item_count;
        e.full = item_count;
        e.mutex = 1;
        snprintf(e.message, sizeof(e.message), "Consumed item %d from slot %d.", item, slot);
        pthread_mutex_lock(&log_lock);
        e.seq = ++event_count;
        if (event_count <= MAX_EVENTS) events[event_count - 1] = e;
        pthread_mutex_unlock(&log_lock);
        sem_post(&sem_mutex);
        sem_post(&sem_empty);

        delay_ms(cons_delay);
    }
    return NULL;
}

int main(void) {
    if (scanf("%d %d %d %d", &cap, &total_items, &prod_delay, &cons_delay) != 4) {
        printf("{\"error\":\"Expected capacity, items, producer delay and consumer delay.\"}\n");
        return 0;
    }
    if (cap < 1 || cap > MAX_CAP || total_items < 1 || total_items > MAX_ITEMS ||
        prod_delay < 0 || prod_delay > 2000 || cons_delay < 0 || cons_delay > 2000) {
        printf("{\"error\":\"Use a buffer of 1-%d slots, 1-%d items and delays of 0-2000 ms.\"}\n", MAX_CAP, MAX_ITEMS);
        return 0;
    }
    for (int i = 0; i < MAX_CAP; i++) buffer[i] = 0;

    sem_init(&sem_empty, 0, (unsigned)cap);
    sem_init(&sem_full, 0, 0);
    sem_init(&sem_mutex, 0, 1);

    pthread_t p, c;
    if (pthread_create(&p, NULL, producer, NULL) != 0 ||
        pthread_create(&c, NULL, consumer, NULL) != 0) {
        printf("{\"error\":\"Could not create threads.\"}\n");
        return 1;
    }
    pthread_join(p, NULL);
    pthread_join(c, NULL);

    sem_destroy(&sem_empty);
    sem_destroy(&sem_full);
    sem_destroy(&sem_mutex);

    printf("{\n");
    printf("  \"capacity\": %d,\n", cap);
    printf("  \"items\": %d,\n", total_items);
    printf("  \"producer_delay_ms\": %d,\n", prod_delay);
    printf("  \"consumer_delay_ms\": %d,\n", cons_delay);
    printf("  \"produced\": %d,\n", total_items);
    printf("  \"consumed\": %d,\n", total_items);
    printf("  \"events\": [\n");
    int shown = event_count > MAX_EVENTS ? MAX_EVENTS : event_count;
    for (int i = 0; i < shown; i++) {
        Event *e = &events[i];
        printf("    {\"seq\": %d, \"type\": \"%s\", \"actor\": \"%s\", \"item\": %d, \"slot\": %d, \"count\": %d, \"empty\": %d, \"full\": %d, \"mutex\": %d, \"buffer\": [",
               e->seq, e->type, e->actor, e->item, e->slot, e->count, e->empty, e->full, e->mutex);
        for (int k = 0; k < cap; k++) printf("%d%s", e->buffer[k], k + 1 < cap ? "," : "");
        printf("], \"message\": \"%s\"}%s\n", e->message, i + 1 < shown ? "," : "");
    }
    printf("  ]\n");
    printf("}\n");
    return 0;
}
