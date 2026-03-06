// =============================================================================
// MEMORY TOP - REPLICATED MEMORY ARCHITECTURE (Architecture 5)
// =============================================================================
// Creates NUM_REPLICAS physical copies of the SRAM.
// - Writes are broadcast to ALL replicas simultaneously.
// - Reads are served from each port's OWN dedicated replica — zero arbitration.
// =============================================================================

module memory_top_replicated #(
    parameter DATA_WIDTH    = 32,
    parameter ADDR_WIDTH    = 16,
    parameter NUM_REPLICAS  = 4,
    parameter PIPELINE_DEPTH = 1
)(
    input  wire                                       clk,
    input  wire                                       reset,

    // All ports share one write channel (broadcast)
    input  wire [NUM_REPLICAS-1:0]                    port_req,
    input  wire [NUM_REPLICAS-1:0]                    port_we,
    // Replicated uses a shared address bus; each port uses a flattened slice
    input  wire [(NUM_REPLICAS*ADDR_WIDTH)-1:0]       port_addr,
    input  wire [(NUM_REPLICAS*DATA_WIDTH)-1:0]       port_wdata,

    // Per-port read response (served from own replica)
    output wire [(NUM_REPLICAS*DATA_WIDTH)-1:0]       port_rdata,
    output wire [NUM_REPLICAS-1:0]                    port_rvalid
);

    localparam DEPTH = (2**ADDR_WIDTH);

    genvar r;
    generate
        for (r = 0; r < NUM_REPLICAS; r = r + 1) begin : replica_banks

            // Each replica has its own SRAM
            wire [ADDR_WIDTH-1:0] r_addr  = port_addr [r*ADDR_WIDTH +: ADDR_WIDTH];
            wire [DATA_WIDTH-1:0] r_wdata = port_wdata[r*DATA_WIDTH +: DATA_WIDTH];
            wire [DATA_WIDTH-1:0] r_rdata;
            wire                  r_we    = port_req[r] & port_we[r];

            memory_bank #(
                .DATA_WIDTH(DATA_WIDTH),
                .ADDR_WIDTH(ADDR_WIDTH)
            ) sram (
                .clk       (clk),
                .we        (r_we),
                .addr      (r_addr),
                .write_data(r_wdata),
                .read_data (r_rdata)
            );

            if (PIPELINE_DEPTH > 0) begin : pipelined
                pipeline_stage #(.WIDTH(DATA_WIDTH)) pipe (
                    .clk      (clk),
                    .reset    (reset),
                    .data_in  (r_rdata),
                    .valid_in (port_req[r] & ~port_we[r]),
                    .data_out (port_rdata [r*DATA_WIDTH +: DATA_WIDTH]),
                    .valid_out(port_rvalid[r])
                );
            end else begin : bypass
                assign port_rdata [r*DATA_WIDTH +: DATA_WIDTH] = r_rdata;
                assign port_rvalid[r] = port_req[r] & ~port_we[r];
            end

        end
    endgenerate

endmodule
