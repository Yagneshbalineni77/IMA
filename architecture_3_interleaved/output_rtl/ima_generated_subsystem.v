// =============================================================================
// INTELLIGENT MEMORY ARCHITECT (IMA) — AUTO-GENERATED OUTPUT
// DO NOT EDIT MANUALLY. Re-run generator.py to regenerate.
// Architecture   : INTERLEAVED
// Total Ports    : 2
// Memory Banks   : 4
// Data Width     : 32 bits
// Address Width  : 14 bits
// Arbiter        : round_robin
// Pipeline Depth : 1
// Clock Target   : 500 MHz
// =============================================================================

module ima_generated_subsystem (
    input  wire                                          clk,
    input  wire                                          reset,
    input  wire [2-1:0]              port_req,
    input  wire [2-1:0]              port_we,
    input  wire [(2*14)-1:0] port_addr,
    input  wire [(2*32)-1:0] port_wdata,
    output wire [(2*32)-1:0] port_rdata,
    output wire [2-1:0]              port_rvalid
);
    // Interleaved crossbar: LSB routing => sequential addresses hit different banks in parallel
    // Theoretical peak BW = 4 banks x 32b x 500MHz
    memory_top_interleaved #(
        .DATA_WIDTH(32),
        .ADDR_WIDTH(14),
        .NUM_BANKS(4),
        .NUM_PORTS(2),
        .PIPELINE_DEPTH(1)
    ) optimized_memory_core (
        .clk(clk), .reset(reset),
        .port_req(port_req), .port_we(port_we),
        .port_addr(port_addr), .port_wdata(port_wdata),
        .port_rdata(port_rdata), .port_rvalid(port_rvalid)
    );
endmodule
