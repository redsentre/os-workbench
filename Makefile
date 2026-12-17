CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11
LDFLAGS ?=

BIN := bin
TARGETS := $(BIN)/p1_process_calls $(BIN)/p2_cpu_scheduling $(BIN)/p3_producer_consumer \
           $(BIN)/p4_ipc_fifo $(BIN)/p5_bankers $(BIN)/p6_memory_allocation \
           $(BIN)/p7_page_replacement $(BIN)/p8_file_organization \
           $(BIN)/p9_linked_allocation $(BIN)/p10_disk_scan

all: $(TARGETS)

$(BIN):
	mkdir -p $(BIN)

$(BIN)/p1_process_calls: c/p1_process_calls.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p2_cpu_scheduling: c/p2_cpu_scheduling.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p3_producer_consumer: c/p3_producer_consumer.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ -pthread $(LDFLAGS)
$(BIN)/p4_ipc_fifo: c/p4_ipc_fifo.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p5_bankers: c/p5_bankers.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p6_memory_allocation: c/p6_memory_allocation.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p7_page_replacement: c/p7_page_replacement.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p8_file_organization: c/p8_file_organization.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p9_linked_allocation: c/p9_linked_allocation.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)
$(BIN)/p10_disk_scan: c/p10_disk_scan.c | $(BIN)
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

clean:
	rm -rf $(BIN)

.PHONY: all clean
