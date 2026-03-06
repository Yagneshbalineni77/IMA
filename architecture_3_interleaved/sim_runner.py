"""
=============================================================================
IMA Generator — Simulation Runner
=============================================================================
Selects the right testbench for the selected architecture, compiles with
Icarus Verilog (iverilog), runs the simulation (vvp), and opens GTKWave.

Prerequisites:
  Install Icarus Verilog (includes GTKWave):
  winget install --id Icarus.IcarusVerilog -e
  OR download from: http://bleyer.org/icarus/
=============================================================================
"""

import os
import subprocess
import sys

# Directory containing all .v files
HERE = os.path.dirname(os.path.abspath(__file__))

# Map architecture → testbench filename
TB_MAP = {
    "monolithic":  "tb_monolithic.v",
    "banked":      "tb_banked.v",
    "interleaved": "tb_memory_interleaved.v",
    "multi_port":  "tb_multi_port.v",
    "replicated":  "tb_replicated.v",
}

# RTL source files needed per architecture
RTL_SOURCES = {
    "monolithic": [
        "memory_bank.v",
        "pipeline_stage.v",
    ],
    "banked": [
        "address_map_block.v",
        "bank_selector.v",
        "arbiter_round_robin.v",
        "arbiter_priority.v",
        "arbiter_age_based.v",
        "memory_bank.v",
        "read_mux.v",
        "pipeline_stage.v",
        "memory_top_banked.v",
    ],
    "interleaved": [
        "address_map_interleaved.v",
        "bank_selector.v",
        "arbiter_round_robin.v",
        "memory_bank.v",
        "read_mux.v",
        "pipeline_stage.v",
        "memory_top_interleaved.v",
    ],
    "multi_port": [
        "address_map_interleaved.v",
        "bank_selector.v",
        "arbiter_round_robin.v",
        "arbiter_priority.v",
        "arbiter_age_based.v",
        "memory_bank.v",
        "read_mux.v",
        "pipeline_stage.v",
        "memory_top_multi_port.v",
    ],
    "replicated": [
        "write_broadcast.v",
        "memory_bank.v",
        "read_mux.v",
        "pipeline_stage.v",
        "memory_top_replicated.v",
    ],
}


def _find_iverilog():
    """Locate iverilog executable."""
    candidates = [
        "iverilog",
        r"C:\iverilog\bin\iverilog.exe",
        r"C:\Program Files\iverilog\bin\iverilog.exe",
    ]
    for c in candidates:
        try:
            subprocess.run([c, "-V"], capture_output=True, check=True)
            return c
        except Exception:
            continue
    return None


def _find_gtkwave():
    """Locate gtkwave executable."""
    candidates = [
        "gtkwave",
        r"C:\iverilog\gtkwave\bin\gtkwave.exe",
        r"C:\Program Files\iverilog\gtkwave\bin\gtkwave.exe",
    ]
    for c in candidates:
        try:
            r = subprocess.run([c, "-V"], capture_output=True)
            if r.returncode == 0:
                return c
        except Exception:
            continue
    return None


def run_simulation(result, tb_code, tb_filename):
    """
    Runs the full simulation pipeline for the given architecture result dict.
    Returns a string log to display in the GUI / terminal.
    """
    arch    = result["architecture"]
    log     = []

    log.append(f"{'=' * 55}")
    log.append(f"  IMA SIMULATION RUNNER")
    log.append(f"  Architecture : {arch.upper()}")
    log.append(f"{'=' * 55}\\n")

    # Write dynamically generated testbench to output_rtl
    os.makedirs(os.path.join(HERE, "output_rtl"), exist_ok=True)
    tb_path = os.path.join(HERE, "output_rtl", tb_filename)
    with open(tb_path, "w") as f:
        f.write(tb_code)
    log.append(f"✅  Saved dynamic PPA Testbench: {os.path.basename(tb_path)}")

    # ── Check iverilog ────────────────────────────────────────────────────
    iverilog = _find_iverilog()
    if not iverilog:
        msg = (
            "❌  Icarus Verilog not found!\\n\\n"
            "Install with:\\n"
            "  winget install --id Icarus.IcarusVerilog -e\\n"
            "OR download from:\\n"
            "  http://bleyer.org/icarus/\\n"
        )
        log.append(msg)
        return "\\n".join(log)

    log.append(f"✅  iverilog found: {iverilog}")

    # ── Resolve source files ──────────────────────────────────────────────
    sources = RTL_SOURCES.get(arch, [])
    src_paths = [tb_path] # Start compilation list with the generated testbench
    missing = []

    for src in sources:
        path = os.path.join(HERE, src)
        if os.path.exists(path):
            src_paths.append(path)
        else:
            missing.append(src)

    if missing:
        log.append(f"\n⚠  Missing source files:")
        for m in missing:
            log.append(f"   • {m}")
        log.append("   (Stub files needed — see architecture RTL folder)\n")

    # Remove missing from compile list and proceed with what we have
    vcd_file  = os.path.join(HERE, "output_rtl", f"{arch}_sim.vcd")
    out_exe   = os.path.join(HERE, "output_rtl", f"{arch}_sim.out")
    os.makedirs(os.path.join(HERE, "output_rtl"), exist_ok=True)

    if not src_paths:
        log.append("❌  No source files found. Cannot simulate.")
        return "\n".join(log)

    # ── Compile ───────────────────────────────────────────────────────────
    log.append(f"\n📦  Compiling {len(src_paths)} source file(s)...")
    for s in src_paths:
        log.append(f"   + {os.path.basename(s)}")

    compile_cmd = [iverilog, "-g2012", "-o", out_exe] + src_paths
    try:
        r = subprocess.run(compile_cmd, capture_output=True, text=True)
        if r.stdout: log.append(r.stdout)
        if r.returncode != 0:
            log.append(f"\n❌  Compile failed:\n{r.stderr}")
            return "\n".join(log)
        log.append(f"✅  Compiled → {os.path.basename(out_exe)}")
    except Exception as e:
        log.append(f"❌  Compile error: {e}")
        return "\n".join(log)

    # ── Run simulation ────────────────────────────────────────────────────
    log.append(f"\\n▶   Running simulation (vvp)...")
    vvp = os.path.join(os.path.dirname(iverilog), "vvp" + (".exe" if os.name == "nt" else ""))
    try:
        r = subprocess.run([vvp, out_exe], capture_output=True, text=True, timeout=30)
        sim_out = r.stdout or ""
        log.append(sim_out if sim_out else "(no $display output)")
        if r.returncode != 0:
            log.append(f"\n⚠  vvp exited with code {r.returncode}")
            if r.stderr: log.append(r.stderr)
    except subprocess.TimeoutExpired:
        log.append("❌  Simulation timed out (>30s). Check for infinite loops in testbench.")
        return "\n".join(log)
    except Exception as e:
        log.append(f"❌  vvp error: {e}")
        return "\n".join(log)

    # ── Check for VCD ─────────────────────────────────────────────────────
    if os.path.exists(vcd_file):
        log.append(f"\n✅  VCD waveform file generated: {os.path.basename(vcd_file)}")
    else:
        # Try generic name from $dumpfile in testbench
        generic_vcd = os.path.join(HERE, f"{arch}_sim.vcd")
        interleaved_vcd = os.path.join(HERE, "interleaved_sim.vcd")
        for candidate in [generic_vcd, interleaved_vcd]:
            if os.path.exists(candidate):
                vcd_file = candidate
                log.append(f"\n✅  VCD found: {os.path.basename(vcd_file)}")
                break
        else:
            log.append("\n⚠  No VCD file found. Check $dumpfile path in testbench.")

    # ── Launch GTKWave ────────────────────────────────────────────────────
    gtkwave = _find_gtkwave()
    if gtkwave and os.path.exists(vcd_file):
        log.append(f"\n🌊  Launching GTKWave...")
        try:
            subprocess.Popen([gtkwave, vcd_file])
            log.append(f"✅  GTKWave opened with {os.path.basename(vcd_file)}")
        except Exception as e:
            log.append(f"⚠  GTKWave launch failed: {e}")
    elif not gtkwave:
        log.append(f"\n⚠  GTKWave not found. Open manually:\n   {vcd_file}")

    log.append(f"\\n{'=' * 55}")
    log.append(f"  Simulation complete.")
    log.append(f"{'=' * 55}\\n")
    return "\\n".join(log)

if __name__ == "__main__":
    pass
