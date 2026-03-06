"""
=============================================================================
INTELLIGENT MEMORY ARCHITECT (IMA) Generator — Full Decision Engine
=============================================================================
Handles all 11 input parameters, selects from 6 memory architectures,
applies pipeline safety overrides, and auto-generates a parameterized
Verilog wrapper (ima_generated_subsystem.v).

Architecture Map:
  Arch 1 — Monolithic       : Single port, zero overhead
  Arch 2 — Banked           : Multi-bank, random access pattern
  Arch 3 — Interleaved      : Multi-bank, sequential access, max bandwidth
  Arch 4 — Multi-Port       : High port count crossbar matrix
  Arch 5 — Replicated       : Read-heavy, latency-optimized
  Arch 6 — Pipelined Overlay: Automatically applied at high clock speeds

Parameters (from config.json):
  Decision  : num_ports, read_ports, write_ports, priority,
              access_pattern, max_banks, clock_frequency
  Sizing    : memory_size, data_width
  Override  : pipeline_depth, arbiter_type
=============================================================================
"""

import json
import math
import os


# =============================================================================
# PARAMETER LOADING
# =============================================================================

def load_config(filepath="config.json"):
    """Reads all 11 user parameters from config.json."""
    with open(filepath, "r") as f:
        return json.load(f)


# =============================================================================
# INTELLIGENT ARCHITECTURE SELECTOR — FULL DECISION ENGINE
# =============================================================================

def intelligent_architecture_selector(config):
    """
    Processes all 11 parameters across three categories:
      1. Decision params  → which architecture to build
      2. Sizing params    → how wide the wires are (ADDR_WIDTH)
      3. Override params  → safety validation and correction
    """

    # --- 1. EXTRACT ALL 11 PARAMETERS ---
    mem_size_kb   = config["memory_size"]
    data_width    = config["data_width"]
    ports         = config["num_ports"]
    reads         = config["read_ports"]
    writes        = config["write_ports"]
    priority      = config["priority"]
    clock         = config["clock_frequency"]
    pattern       = config["access_pattern"]
    banks         = config["max_banks"]
    user_pipeline = config["pipeline_depth"]
    user_arbiter  = config["arbiter_type"]

    reasoning = []

    # --- 2. SIZING PARAMETERS: Calculate ADDR_WIDTH ---
    # memory_size (KB) + data_width (bits) → total addressable words → log2 → bits
    total_bytes    = mem_size_kb * 1024
    bytes_per_word = data_width // 8
    total_words    = total_bytes // bytes_per_word
    addr_width     = math.ceil(math.log2(total_words))
    reasoning.append(
        f"SIZING | ADDR_WIDTH = {addr_width} bits "
        f"[{mem_size_kb}KB / {data_width}-bit word = {total_words} words => log2({total_words}) = {addr_width}]"
    )

    # --- 3. ARCHITECTURE DECISION TREE ---

    if ports == 1:
        # ARCH 1: Single-port monolithic — simplest possible, zero overhead
        selected_arch = "monolithic"
        actual_banks  = 1
        final_arbiter = "none"   # Arbiter is useless with one port — forced override
        reasoning.append(
            "DECISION | Arch 1 MONOLITHIC selected: "
            "Single port requires zero-overhead direct memory. Arbiter forced to 'none'."
        )

    elif reads > writes and priority == "latency":
        # ARCH 5: Replicated — read-heavy workloads, each port gets its own copy
        selected_arch = "replicated"
        actual_banks  = ports    # One replica per read port
        final_arbiter = "none"   # Reads never collide across replicas
        reasoning.append(
            f"DECISION | Arch 5 REPLICATED selected: "
            f"Read-dominant ({reads}R/{writes}W) + latency priority => {ports} replicas, no arbiter needed."
        )

    elif pattern == "sequential" and priority == "bandwidth":
        # ARCH 3: Interleaved — sequential access pattern, LSB-based bank routing
        selected_arch = "interleaved"
        # Banks MUST be power of 2 for zero-gate LSB routing: addr % 2^k = addr[k-1:0]
        actual_banks  = 2 ** int(math.log2(banks)) if banks > 1 else 2
        final_arbiter = user_arbiter
        reasoning.append(
            f"DECISION | Arch 3 INTERLEAVED selected: "
            f"Sequential + bandwidth priority => LSB interleaving. "
            f"Banks clamped to {actual_banks} (nearest power of 2 ≤ {banks})."
        )

    elif ports >= 4 and clock >= 500:
        # ARCH 4: Multi-Port — high port count at high clock requires full crossbar matrix
        # Threshold: ports >= 4 AND clock >= 500MHz distinguishes from standard banked
        selected_arch = "multi_port"
        actual_banks  = banks
        final_arbiter = user_arbiter
        reasoning.append(
            f"DECISION | Arch 4 MULTI-PORT selected: "
            f"{ports} ports at {clock}MHz (>=4 ports, >=500MHz) => full P×N crossbar routing matrix."
        )

    else:
        # ARCH 2: Standard Banked — general multi-bank parallel access
        selected_arch = "banked"
        actual_banks  = banks
        final_arbiter = user_arbiter
        reasoning.append(
            "DECISION | Arch 2 BANKED selected: "
            "General-purpose multi-bank architecture for parallel random access."
        )

    # --- 4. PIPELINE SAFETY OVERRIDE (Arch 6 Overlay) ---
    # If user sets pipeline_depth too low for the target clock, we override
    # to prevent timing violations (setup/hold failures at high Fmax).
    required_pipeline = 0
    if   clock >= 1500: required_pipeline = 3
    elif clock >= 1000: required_pipeline = 2
    elif clock >= 500:  required_pipeline = 1

    final_pipeline = max(user_pipeline, required_pipeline)

    if final_pipeline > user_pipeline:
        reasoning.append(
            f"OVERRIDE | Arch 6 PIPELINE OVERLAY: "
            f"User requested depth={user_pipeline} but {clock}MHz clock physically requires "
            f"depth={final_pipeline} to meet timing. Overriding to prevent timing violations."
        )
    else:
        reasoning.append(
            f"PIPELINE | depth={final_pipeline} (user requested={user_pipeline}, "
            f"clock={clock}MHz requires={required_pipeline}) — no override needed."
        )

    return {
        "architecture":  selected_arch,
        "data_width":    data_width,
        "addr_width":    addr_width,
        "num_banks":     actual_banks,
        "num_ports":     ports,
        "arbiter_type":  final_arbiter,
        "pipeline_depth": final_pipeline,
        "decision_log":  reasoning,
        "clock":         clock,
        "mem_size_kb":   mem_size_kb,
    }


# =============================================================================
# VERILOG WRAPPER GENERATORS — One per architecture
# =============================================================================

def _header(params):
    """Common file header block."""
    return f"""\
// =============================================================================
// INTELLIGENT MEMORY ARCHITECT (IMA) — AUTO-GENERATED OUTPUT
// DO NOT EDIT MANUALLY. Re-run generator.py to regenerate.
// Architecture   : {params['architecture'].upper()}
// Total Ports    : {params['num_ports']}
// Memory Banks   : {params['num_banks']}
// Data Width     : {params['data_width']} bits
// Address Width  : {params['addr_width']} bits
// Arbiter        : {params['arbiter_type']}
// Pipeline Depth : {params['pipeline_depth']}
// Clock Target   : {params['clock']} MHz
// =============================================================================
"""


def generate_monolithic(params, output_dir):
    """Arch 1: Monolithic — single port, direct SRAM, no arbiter."""
    code = _header(params) + f"""
module ima_generated_subsystem (
    input  wire                          clk,
    input  wire                          we,
    input  wire [{params['addr_width']}-1:0] addr,
    input  wire [{params['data_width']}-1:0] write_data,
    output wire [{params['data_width']}-1:0] read_data
);
    // Direct single-port SRAM instantiation — zero overhead
    memory_bank #(
        .DATA_WIDTH({params['data_width']}),
        .ADDR_WIDTH({params['addr_width']})
    ) sram (
        .clk(clk), .we(we), .addr(addr),
        .write_data(write_data), .read_data(read_data)
    );
endmodule
"""
    return code


def generate_banked(params, output_dir):
    """Arch 2: Standard Banked — block-mapped, parallel banks."""
    code = _header(params) + f"""
module ima_generated_subsystem (
    input  wire                                          clk,
    input  wire                                          reset,
    input  wire [{params['num_ports']}-1:0]              port_req,
    input  wire [{params['num_ports']}-1:0]              port_we,
    input  wire [({params['num_ports']}*{params['addr_width']})-1:0] port_addr,
    input  wire [({params['num_ports']}*{params['data_width']})-1:0] port_wdata,
    output wire [({params['num_ports']}*{params['data_width']})-1:0] port_rdata,
    output wire [{params['num_ports']}-1:0]              port_rvalid,
    output wire [{params['num_ports']}-1:0]              port_stall
);
    // Block-mapped banked memory using address_map_block + arbiter_{params['arbiter_type']}
    memory_top_banked #(
        .DATA_WIDTH({params['data_width']}),
        .ADDR_WIDTH({params['addr_width']}),
        .NUM_BANKS({params['num_banks']}),
        .NUM_PORTS({params['num_ports']}),
        .PIPELINE_DEPTH({params['pipeline_depth']})
    ) core (
        .clk(clk), .reset(reset),
        .port_req(port_req), .port_we(port_we),
        .port_addr(port_addr), .port_wdata(port_wdata),
        .port_rdata(port_rdata), .port_rvalid(port_rvalid),
        .port_stall(port_stall)
    );
endmodule
"""
    return code


def generate_interleaved(params, output_dir):
    """Arch 3: Interleaved — LSB bank routing, max sequential bandwidth."""
    code = _header(params) + f"""
module ima_generated_subsystem (
    input  wire                                          clk,
    input  wire                                          reset,
    input  wire [{params['num_ports']}-1:0]              port_req,
    input  wire [{params['num_ports']}-1:0]              port_we,
    input  wire [({params['num_ports']}*{params['addr_width']})-1:0] port_addr,
    input  wire [({params['num_ports']}*{params['data_width']})-1:0] port_wdata,
    output wire [({params['num_ports']}*{params['data_width']})-1:0] port_rdata,
    output wire [{params['num_ports']}-1:0]              port_rvalid,
    output wire [{params['num_ports']}-1:0]              port_stall
);
    // Interleaved crossbar: LSB routing => sequential addresses hit different banks in parallel
    // Theoretical peak BW = {params['num_banks']} banks x {params['data_width']}b x {params['clock']}MHz
    memory_top_interleaved #(
        .DATA_WIDTH({params['data_width']}),
        .ADDR_WIDTH({params['addr_width']}),
        .NUM_BANKS({params['num_banks']}),
        .NUM_PORTS({params['num_ports']}),
        .PIPELINE_DEPTH({params['pipeline_depth']})
    ) optimized_memory_core (
        .clk(clk), .reset(reset),
        .port_req(port_req), .port_we(port_we),
        .port_addr(port_addr), .port_wdata(port_wdata),
        .port_rdata(port_rdata), .port_rvalid(port_rvalid),
        .port_stall(port_stall)
    );
endmodule
"""
    return code


def generate_multi_port(params, output_dir):
    """Arch 4: Multi-Port — full NxM crossbar for high port count."""
    code = _header(params) + f"""
module ima_generated_subsystem (
    input  wire                                          clk,
    input  wire                                          reset,
    input  wire [{params['num_ports']}-1:0]              port_req,
    input  wire [{params['num_ports']}-1:0]              port_we,
    input  wire [({params['num_ports']}*{params['addr_width']})-1:0] port_addr,
    input  wire [({params['num_ports']}*{params['data_width']})-1:0] port_wdata,
    output wire [({params['num_ports']}*{params['data_width']})-1:0] port_rdata,
    output wire [{params['num_ports']}-1:0]              port_rvalid,
    output wire [{params['num_ports']}-1:0]              port_stall
);
    // Full {params['num_ports']}x{params['num_banks']} crossbar matrix
    // Arbiter: {params['arbiter_type']} per bank
    memory_top_multi_port #(
        .DATA_WIDTH({params['data_width']}),
        .ADDR_WIDTH({params['addr_width']}),
        .NUM_BANKS({params['num_banks']}),
        .NUM_PORTS({params['num_ports']}),
        .PIPELINE_DEPTH({params['pipeline_depth']})
    ) crossbar_core (
        .clk(clk), .reset(reset),
        .port_req(port_req), .port_we(port_we),
        .port_addr(port_addr), .port_wdata(port_wdata),
        .port_rdata(port_rdata), .port_rvalid(port_rvalid),
        .port_stall(port_stall)
    );
endmodule
"""
    return code


def generate_replicated(params, output_dir):
    """Arch 5: Replicated — one SRAM copy per read port, write broadcast."""
    code = _header(params) + f"""
module ima_generated_subsystem (
    input  wire                                          clk,
    input  wire                                          reset,
    input  wire [{params['num_ports']}-1:0]              port_req,
    input  wire [{params['num_ports']}-1:0]              port_we,
    input  wire [{params['addr_width']}-1:0]             shared_addr,
    input  wire [{params['data_width']}-1:0]             write_data,
    output wire [({params['num_ports']}*{params['data_width']})-1:0] port_rdata,
    output wire [{params['num_ports']}-1:0]              port_rvalid
);
    // {params['num_banks']} replicas — writes broadcast to all, reads served in parallel
    // No arbiter needed: each port reads its own dedicated replica
    memory_top_replicated #(
        .DATA_WIDTH({params['data_width']}),
        .ADDR_WIDTH({params['addr_width']}),
        .NUM_REPLICAS({params['num_banks']}),
        .PIPELINE_DEPTH({params['pipeline_depth']})
    ) replicated_core (
        .clk(clk), .reset(reset),
        .port_req(port_req), .port_we(port_we),
        .shared_addr(shared_addr), .write_data(write_data),
        .port_rdata(port_rdata), .port_rvalid(port_rvalid)
    );
endmodule
"""
    return code


# =============================================================================
# DISPATCH TABLE — maps architecture name to generator function
# =============================================================================

ARCH_GENERATORS = {
    "monolithic":  generate_monolithic,
    "banked":      generate_banked,
    "interleaved": generate_interleaved,
    "multi_port":  generate_multi_port,
    "replicated":  generate_replicated,
}


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("\n" + "=" * 65)
    print("  INTELLIGENT MEMORY ARCHITECT (IMA) — Decision Engine v2.0")
    print("=" * 65)

    # Load config
    config = load_config("config.json")
    print(f"\n[Input] Loaded config.json with {len(config)} parameters.")

    # Run full decision engine
    params = intelligent_architecture_selector(config)

    # Print decision log
    print("\n[Decision Log]")
    for i, line in enumerate(params["decision_log"], 1):
        print(f"  {i}. {line}")

    # Print final hardware parameters
    print("\n[Final Hardware Parameters]")
    print(f"  Architecture  : {params['architecture'].upper()}")
    print(f"  DATA_WIDTH    : {params['data_width']} bits")
    print(f"  ADDR_WIDTH    : {params['addr_width']} bits")
    print(f"  NUM_BANKS     : {params['num_banks']}")
    print(f"  NUM_PORTS     : {params['num_ports']}")
    print(f"  ARBITER       : {params['arbiter_type']}")
    print(f"  PIPELINE_DEPTH: {params['pipeline_depth']}")

    # Generate Verilog wrapper
    output_dir = "output_rtl"
    os.makedirs(output_dir, exist_ok=True)

    arch = params["architecture"]
    generator_fn = ARCH_GENERATORS.get(arch)

    if generator_fn is None:
        print(f"\n[ERROR] No generator found for architecture '{arch}'.")
        return

    verilog_code = generator_fn(params, output_dir)
    output_path = os.path.join(output_dir, "ima_generated_subsystem.v")

    with open(output_path, "w") as f:
        f.write(verilog_code)

    peak_bw = (params['num_banks'] * params['data_width'] * params['clock']) / 1e3
    print(f"\n[Output]")
    print(f"  ✅ Generated  : {output_path}")
    print(f"  Peak BW est. : {peak_bw:.1f} GB/s  "
          f"({params['num_banks']} banks × {params['data_width']}b × {params['clock']}MHz)")
    print("\n🚀 IMA Generator complete. RTL ready for synthesis.\n")


if __name__ == "__main__":
    main()
