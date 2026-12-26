#!/usr/bin/env python3
"""Run exactly one benchmark child process, attach OS resource counters where available."""
from __future__ import annotations
import json
import pathlib
import subprocess
import sys
import time

def main():
    result_path = pathlib.Path(sys.argv[1])
    started = time.perf_counter()
    completed = subprocess.run(sys.argv[2:])
    elapsed = time.perf_counter() - started
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)
    output = json.loads(result_path.read_text())
    counters = {"child_wall_seconds": round(elapsed, 5), "source": "subprocess wall clock"}
    try:
        import resource
        stats = resource.getrusage(resource.RUSAGE_CHILDREN)
        counters.update({"peak_resident_memory_kib": int(stats.ru_maxrss / (1024 if sys.platform == "darwin" else 1)),
                         "cpu_user_seconds": round(stats.ru_utime, 5),
                         "cpu_system_seconds": round(stats.ru_stime, 5),
                         "source": "POSIX getrusage of one separately launched headless Godot benchmark process; peak RSS overlaps all populations and imported assets."})
    except (ImportError, AttributeError):
        counters["peak_resident_memory_kib"] = None
        counters["note"] = "Platform lacks POSIX resource counters."
    output["whole_process_resources"] = counters
    result_path.write_text(json.dumps(output, indent=2)+"\n")
if __name__ == "__main__":
    main()
