"""Compile bounded scenarios and parse the simulator's real scoreboard output."""
from functools import lru_cache
from pathlib import Path
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock

ROOT = Path(__file__).resolve().parents[1]
DEPTHS = (4, 8, 16, 32)
MODES = {
    "write-heavy": (2, 7),
    "read-heavy": (7, 2),
    "alternating": (3, 5),
}
_lock = Lock()
_build_dir = TemporaryDirectory(prefix="clockbridge-")


def executable(env, name):
    value = os.environ.get(env) or shutil.which(name)
    if not value:
        raise RuntimeError(f"Install Icarus Verilog or set {env}.")
    return value


def run(argv):
    call = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=12)
    if call.returncode:
        details = (call.stderr + "\n" + call.stdout).strip().splitlines()
        failure = next((line for line in reversed(details) if "FATAL:" in line or "Error:" in line), None)
        raise RuntimeError(failure or f"Simulator exited with status {call.returncode}.")
    return call.stdout


@lru_cache(maxsize=4)
def compiled(depth):
    target = Path(_build_dir.name) / f"fifo-{depth}.vvp"
    run([executable("CLOCKBRIDGE_IVERILOG", "iverilog"), "-g2012",
         "-s", "fifo_tb", f"-Pfifo_tb.ADDR_BITS={depth.bit_length()-1}", "-o", str(target),
         str(ROOT / "rtl/async_fifo.sv"), str(ROOT / "sim/fifo_tb.sv")])
    return target


def simulate(depth=8, mode="write-heavy", cycles=480, seed=42):
    if type(depth) is not int or depth not in DEPTHS:
        raise ValueError("Choose a FIFO depth of 4, 8, 16 or 32.")
    if not isinstance(mode, str) or mode not in MODES:
        raise ValueError("Choose a known workload.")
    if type(cycles) is not int or not 160 <= cycles <= 1400:
        raise ValueError("Active simulation time must be 160–1,400 ns.")
    if type(seed) is not int or not 1 <= seed <= 2147483647:
        raise ValueError("Seed must be an integer from 1 to 2,147,483,647.")
    write, read = MODES[mode]
    with _lock:
        image = compiled(depth)
        trace = run([executable("CLOCKBRIDGE_VVP", "vvp"), str(image),
                     f"+write_half={write}", f"+read_half={read}", f"+duration={cycles}", f"+seed={seed}"])
    events, summary = [], None
    for line in trace.splitlines():
        kind, _, values = line.partition(",")
        if kind == "EVENT":
            time, w_edge, r_edge, w_req, r_req, w_ok, r_ok, occupancy, w_data, r_data = map(int, values.split(","))
            events.append({"ns": time, "w_edge": bool(w_edge), "r_edge": bool(r_edge),
                           "w_req": bool(w_req), "r_req": bool(r_req), "w_ok": bool(w_ok), "r_ok": bool(r_ok),
                           "occupancy": occupancy, "write_data": w_data or None, "read_data": r_data or None})
        elif kind == "PASS":
            accepted, received, full_stalls, empty_stalls, peak = map(int, values.split(","))
            summary = {"written": accepted, "read": received, "write_stalls": full_stalls,
                       "read_stalls": empty_stalls, "peak": peak}
    if summary is None or summary["written"] != summary["read"] or not events:
        raise RuntimeError("The testbench did not emit a verified trace.")
    return {"settings": {"depth": depth, "mode": mode, "duration_ns": cycles, "seed": seed,
                         "write_period_ns": write * 2, "read_period_ns": read * 2},
            "summary": summary, "events": events}
