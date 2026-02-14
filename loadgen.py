#!/usr/bin/env python3
import argparse
import random
import threading
import subprocess
import time
import csv
import sys

def main():
    parser = argparse.ArgumentParser(description='Generate a reproducible CPU workload.')
    parser.add_argument('--seed', type=int, required=True, help='Random seed')
    parser.add_argument('--num_procs', type=int, default=5, help='Number of processes')
    parser.add_argument('--max_start', type=float, default=10.0, help='Maximum start delay (seconds)')
    parser.add_argument('--max_duration', type=float, default=30.0, help='Maximum process duration (seconds)')
    parser.add_argument('--log', type=str, default='workload.log', help='Log file name')
    args = parser.parse_args()

    random.seed(args.seed)

    # Generate process specifications
    procs = []
    for _ in range(args.num_procs):
        start_delay = random.uniform(0, args.max_start)
        duration = random.uniform(1, args.max_duration)
        procs.append((start_delay, duration))

    results = []
    lock = threading.Lock()

    def worker(sched_delay, duration):
        time.sleep(sched_delay)
        actual_start = time.time()

        # For actual scheduler tests on Ubuntu, use the timeout version.
        # For quick macOS testing, use time.sleep (not CPU‑bound but enough to check logging).
        if sys.platform == "darwin":  # macOS
            cmd = ["python3", "-c", f"import time; time.sleep({duration})"]
        else:  # Linux (Ubuntu) – assumes timeout is available
            cmd = ["timeout", str(duration), "python3", "-c", "while True: pass"]

        proc = subprocess.Popen(cmd)
        pid = proc.pid
        proc.wait()
        actual_end = time.time()

        with lock:
            results.append((pid, sched_delay, actual_start, actual_end, duration))

    threads = []
    for sched_delay, duration in procs:
        t = threading.Thread(target=worker, args=(sched_delay, duration))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    # Write log
    with open(args.log, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['pid', 'scheduled_start', 'actual_start', 'actual_end', 'duration'])
        for row in results:
            writer.writerow(row)

    print(f"Log written to {args.log}")

if __name__ == "__main__":
    main()



# Reproducible workload generator. Its purpose is to create a set of processes that start at different times and run for different durations, all controlled by a random seed so you can run the exact same workload again later. This is essential for fairly comparing different schedulers (like FIFO vs MLFQ) because the workload is identical each time.
# Parse arguments:
# --seed: a number that initializes the random generator so the sequence of “random” start times and durations is always the same.
# --num_procs: how many processes to create.
# --max_start: the maximum delay (in seconds) before a process should start. The actual start time for each process is randomly chosen between 0 and max_start.
# --max_duration: the maximum CPU burst length (seconds). Each process gets a random duration between 1 and max_duration.
# --log: the file where the results are saved.
# Generate process specifications:
# For each process, it picks a random start delay and a random duration using the seeded random number generator.
# Launch processes:
# It creates one thread per process. Each thread sleeps for its assigned start delay, then records the actual wall‑clock start time.
# Then it runs a subprocess that burns CPU for the required duration. On macOS (your current environment) it uses time.sleep(duration) as a placeholder because time.sleep doesn’t actually load the CPU, but it lets you test the threading and logging logic. On Linux (later) you’ll replace that with a real CPU‑bound command (e.g., stress-ng).
# After the subprocess finishes, it records the actual end time.
# All records are stored in a thread‑safe list.
# Log the results:
# After all threads finish, it writes a CSV file with columns:
# pid: process ID of the spawned task.
# scheduled_start: the delay we intended (relative to the start of the script).
# actual_start: absolute Unix timestamp when the process really started.
# actual_end: absolute Unix timestamp when it finished.
# duration: the requested duration (as passed to the subprocess).


