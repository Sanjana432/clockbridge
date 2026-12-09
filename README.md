# ClockBridge

ClockBridge verifies a dual-clock FIFO for buffering data between hardware components with independent clocks. The browser runs a real SystemVerilog simulation and displays accepted writes, read order, buffer occupancy, and cycles blocked by the full or empty flag.

## Run

Use Python 3.11 or newer and Icarus Verilog with `iverilog` and `vvp` available on PATH. On Windows, install Icarus in an MSYS2 UCRT64 environment. Use `CLOCKBRIDGE_IVERILOG` and `CLOCKBRIDGE_VVP` to select portable executables with their runtime libraries available.

```console
python -m clockbridge serve
python -m clockbridge simulate --depth 8 --mode write-heavy
python -m unittest discover -s tests -v
```

Open [ClockBridge](http://127.0.0.1:8184/). Run the writer-faster workload to see full-buffer stalls. Run the reader-faster workload to see empty-buffer stalls. Change depth and inspect the trace to see what it improves and where the other clock still limits throughput.

## Design and verification

- The FIFO writes and reads through separate clocked ports. Each domain computes its local flag from its local next pointer and the synchronized remote pointer.
- Binary counters index memory. Gray-coded counters cross the clock domains through two-stage synchronizers. The full comparison inverts the two leading Gray bits to distinguish a wrapped pointer from an empty queue.
- Reset asserts across both domains and releases through a local two-stage reset synchronizer. The testbench drives data before clock edges, compares reads to an independent reference queue, checks one-bit Gray transitions, and drains after the active workload.
- The web API accepts only bounded workload settings, compiles fixed repository sources, and returns scoreboard events. The app runs on localhost.

Digital simulation checks data ordering, fullness and reset behavior for the tested scenarios. Target hardware still needs reset and timing constraints, CDC sign-off, and validation of the chosen dual-port memory implementation. [FIFO design reference](https://www-inst.eecs.berkeley.edu/~cs150/fa10/Collections/Papers/CummingsSNUG2002SJ_FIFO1_rev1_2.pdf)

[Engineering walkthrough](ENGINEERING.md) covers a reproducible comparison, the expected evidence, and the model boundary.
