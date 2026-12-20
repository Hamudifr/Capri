---
name: capri-windows-task-manager
description: "Argus Windows task manager Rust GPUI system monitor. Not Linux top."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-windows-task-manager
Use when: Windows process/system monitor — process list, CPU/memory/disk/GPU per process, sorting/filtering, ending a process, sampling overhead. Owner of the monitor domain (metrics + destructive actions), not of the UI toolkit.
Exclusions: GPUI framework/layout/rendering questions → capri-rust-gpui; Rust ownership/FFI/Win32 API safety → capri-systems-programming; visual design of the dashboard → capri-design; Linux top/htop or generic observability → not this skill.
Workflow: 1) Name target Windows version + privilege level first; metrics available unprivileged vs admin differ, never assume. 2) Sample at a declared interval; diff cumulative counters over elapsed time, never present a raw counter as a rate. 3) Stable process identity = PID + creation time (PIDs recycle); sort/filter on a snapshot, not a mutating list. 4) Destructive actions (kill/suspend/priority): show exact PID+name+path, confirm, refuse system-critical processes by default, log what was done. 5) Measure own overhead (CPU, memory, wakeups) at the chosen interval before claiming lightweight.
Verification: values cross-checked against built-in Task Manager/Performance Monitor on same machine+interval; PID-reuse and process-exit-mid-sample cases tested; kill path tested only on a disposable process; overhead numbers from a timed run, median not best case.
Anti-patterns: polling as fast as possible; killing by name match; trusting process name over path/signature; speedup/smoothness claims without frame+overhead bench.
Mistake-focus: one defect per iteration (wrong metric, stale row, unsafe kill), before/after evidence, neighbour check (sorting fix must not break identity).
Provenance: clean-room concept Ray-lea/Argus trending 2026-12-19, own words. Deepened 2026-12-19 scout C (owner/workflow/verification), own words.
Honest tier: router+ (structured, still no real use; capability unproven until first real task + verdict).
