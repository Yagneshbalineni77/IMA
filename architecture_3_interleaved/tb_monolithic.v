`timescale 1ns / 1ps
// =============================================================================
// TESTBENCH: Monolithic Single-Port Memory (Architecture 1)
// Tests: basic write, read-back, pipeline stage (when enabled)
// =============================================================================

module tb_monolithic;

    parameter DATA_WIDTH = 32;
    parameter ADDR_WIDTH = 10;

    reg                    clk, we;
    reg  [ADDR_WIDTH-1:0]  addr;
    reg  [DATA_WIDTH-1:0]  write_data;
    wire [DATA_WIDTH-1:0]  read_data;

    // Instantiate direct SRAM (Arch 1 — no arbiter, no banks, no mux)
    memory_bank #(
        .DATA_WIDTH(DATA_WIDTH),
        .ADDR_WIDTH(ADDR_WIDTH)
    ) uut (
        .clk(clk), .we(we),
        .addr(addr), .write_data(write_data), .read_data(read_data)
    );

    always #5 clk = ~clk;

    initial begin
        $dumpfile("monolithic_sim.vcd");
        $dumpvars(0, tb_monolithic);

        clk = 0; we = 0; addr = 0; write_data = 0;

        // --- TEST 1: Write to address 0 ---
        #10;
        we = 1; addr = 10'h000; write_data = 32'hDEAD_BEEF;
        #10;
        we = 0;
        $display("[WRITE] addr=0x%h data=0x%h", addr, 32'hDEAD_BEEF);

        // --- TEST 2: Write to address 1 ---
        #5;
        we = 1; addr = 10'h001; write_data = 32'hCAFE_BABE;
        #10;
        we = 0;
        $display("[WRITE] addr=0x%h data=0x%h", addr, 32'hCAFE_BABE);

        // --- TEST 3: Read back address 0 ---
        #10;
        addr = 10'h000;
        #10;
        $display("[READ]  addr=0x%h data=0x%h (expected 0xDEAD_BEEF)", addr, read_data);

        // --- TEST 4: Read back address 1 ---
        #5;
        addr = 10'h001;
        #10;
        $display("[READ]  addr=0x%h data=0x%h (expected 0xCAFE_BABE)", addr, read_data);

        // --- TEST 5: Sequential write burst ---
        $display("\n[TEST 5] Sequential write burst...");
        we = 1;
        repeat(8) begin
            addr = addr + 1;
            write_data = $random;
            #10;
        end
        we = 0;
        $display("[DONE]  Burst complete.\n");

        #20 $finish;
    end

endmodule
