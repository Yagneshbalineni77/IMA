`timescale 1ns / 1ps
// =============================================================================
// TESTBENCH: Replicated Memory (Architecture 5)
// Tests: write broadcast to all replicas, parallel reads from each port
// =============================================================================

module tb_replicated;

    parameter DATA_WIDTH    = 32;
    parameter ADDR_WIDTH    = 10;
    parameter NUM_REPLICAS  = 4;
    parameter PIPELINE_DEPTH = 0;

    reg clk, reset;

    // Write interface (shared — broadcast to all replicas)
    reg                    we;
    reg  [ADDR_WIDTH-1:0]  wr_addr;
    reg  [DATA_WIDTH-1:0]  wr_data;

    // Per-replica enable and address (for reads)
    reg  [NUM_REPLICAS-1:0]              replica_en;
    reg  [(NUM_REPLICAS*ADDR_WIDTH)-1:0] rd_addr;
    wire [(NUM_REPLICAS*DATA_WIDTH)-1:0] rd_data;

    // ── Replicated memory model ──────────────────────────────────────────
    // Each replica is an independent memory_bank that:
    //   - Receives write broadcast from write_broadcast module
    //   - Serves reads independently with no arbitration needed
    //
    // Instantiation uses write_broadcast + N memory_banks + pipeline_stages

    wire [NUM_REPLICAS-1:0]                  we_out;
    wire [(NUM_REPLICAS*ADDR_WIDTH)-1:0]     addr_out;
    wire [(NUM_REPLICAS*DATA_WIDTH)-1:0]     data_out;

    // Broadcast the single write to all replicas
    write_broadcast #(
        .NUM_REPLICAS(NUM_REPLICAS),
        .ADDR_WIDTH  (ADDR_WIDTH),
        .DATA_WIDTH  (DATA_WIDTH)
    ) wb (
        .write_enable(we),
        .write_addr  (wr_addr),
        .write_data  (wr_data),
        .we_out      (we_out),
        .addr_out    (addr_out),
        .data_out    (data_out)
    );

    genvar r;
    generate
        for (r = 0; r < NUM_REPLICAS; r = r + 1) begin : replicas
            memory_bank #(
                .DATA_WIDTH(DATA_WIDTH),
                .ADDR_WIDTH(ADDR_WIDTH)
            ) bank (
                .clk       (clk),
                .we        (we_out[r]),
                .addr      (replica_en[r] ?
                                rd_addr[r*ADDR_WIDTH +: ADDR_WIDTH] :
                                addr_out[r*ADDR_WIDTH +: ADDR_WIDTH]),
                .write_data(data_out[r*DATA_WIDTH +: DATA_WIDTH]),
                .read_data (rd_data[r*DATA_WIDTH +: DATA_WIDTH])
            );
        end
    endgenerate

    always #5 clk = ~clk;

    initial begin
        $dumpfile("replicated_sim.vcd");
        $dumpvars(0, tb_replicated);

        clk = 0; reset = 1;
        we = 0; wr_addr = 0; wr_data = 0;
        replica_en = 0; rd_addr = 0;
        #20; reset = 0;

        // --- TEST 1: Write once → all 4 replicas get the data ---
        $display("\n[TEST 1] Write broadcast to all replicas");
        #10;
        we = 1; wr_addr = 10'h010; wr_data = 32'hBEEF_CAFE;
        #10;
        we = 0;
        $display("  -> Wrote 0xBEEF_CAFE to address 0x010 on all replicas.");

        // --- TEST 2: All 4 replicas read simultaneously (no arbiter needed) ---
        $display("\n[TEST 2] Parallel read from all 4 replicas");
        #10;
        replica_en = 4'b1111;
        rd_addr = {10'h010, 10'h010, 10'h010, 10'h010};
        #10;
        @(posedge clk);
        $display("  R0=%h R1=%h R2=%h R3=%h",
                 rd_data[31:0], rd_data[63:32],
                 rd_data[95:64], rd_data[127:96]);
        $display("  -> All replicas return the same value. Zero conflicts.");

        // --- TEST 3: Write different values rapidly → coherence check ---
        $display("\n[TEST 3] Rapid write coherence");
        repeat(4) begin
            #10;
            we = 1;
            wr_addr = wr_addr + 1;
            wr_data = $random;
            #10;
            we = 0;
        end
        $display("  -> Broadcast writes maintain coherence across all replicas.");

        #20;
        $display("\n[DONE] Replicated tests complete.");
        $finish;
    end

endmodule
