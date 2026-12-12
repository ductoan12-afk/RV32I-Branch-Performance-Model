`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 10/17/2026 03:24:18 PM
// Design Name: Nguyen Duc Toan
// Module Name: tb_fpga_test_loader
// Project Name: 
// Target Devices: 
// Tool Versions: 
// Description: 
// 
// Dependencies: 
// 
// Revision:
// Revision 0.01 - File Created
// Additional Comments:
// 
//////////////////////////////////////////////////////////////////////////////////

module tb_fpga_test_loader;

    logic clk;
    logic reset;

    logic [7:0] rx_data;
    logic       rx_valid;

    logic        cpu_hold;
    logic        bram_en;
    logic        bram_we;
    logic [12:0] bram_addr;
    logic [31:0] bram_data;

    integer write_count;

    // =====================================================
    // 1. CLOCK: 100 MHz
    // =====================================================
    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    // =====================================================
    // 2. LOADER UNDER TEST
    // =====================================================
    fpga_test_loader #(
        .BRAM_WORDS(8192)
    ) dut (
        .clk       (clk),
        .reset     (reset),

        .rx_data   (rx_data),
        .rx_valid  (rx_valid),

        .cpu_hold  (cpu_hold),

        .bram_en   (bram_en),
        .bram_we   (bram_we),
        .bram_addr (bram_addr),
        .bram_data (bram_data)
    );

    // =====================================================
    // 3. SIMULATE ONE RECEIVED UART BYTE
    // =====================================================
    task automatic send_byte(input logic [7:0] data);
        begin
            @(negedge clk);
            rx_data  = data;
            rx_valid = 1'b1;

            @(negedge clk);
            rx_valid = 1'b0;
            rx_data  = 8'h00;

            repeat (2) @(negedge clk);
        end
    endtask

    // =====================================================
    // 4. CHECK BRAM WRITE REQUESTS
    // =====================================================
    always @(posedge clk) begin
        if (!reset && bram_en && bram_we) begin
            case (write_count)

                0: begin
                    if (bram_addr !== 13'd0 ||
                        bram_data !== 32'h0500006F)
                        $fatal(1,
                            "FAIL: write 0, addr=%0d data=%08h",
                            bram_addr, bram_data);

                    $display(
                        "[PASS] BRAM word 0 = %08h",
                        bram_data);
                end

                1: begin
                    if (bram_addr !== 13'd1 ||
                        bram_data !== 32'h30200073)
                        $fatal(1,
                            "FAIL: write 1, addr=%0d data=%08h",
                            bram_addr, bram_data);

                    $display(
                        "[PASS] BRAM word 1 = %08h",
                        bram_data);
                end

                default:
                    $fatal(1, "FAIL: Unexpected extra BRAM write");
            endcase

            write_count = write_count + 1;
        end
    end

    // =====================================================
    // 5. TEST SEQUENCE
    // =====================================================
    initial begin
        reset       = 1'b1;
        rx_data     = 8'h00;
        rx_valid    = 1'b0;
        write_count = 0;

        repeat (5) @(negedge clk);
        reset = 1'b0;

        // CPU must be held while waiting for a program.
        repeat (2) @(negedge clk);
        if (cpu_hold !== 1'b1)
            $fatal(1, "FAIL: CPU is not held in reset");

        $display("=== LOADER TEST START ===");

        // Header: ASCII "LOAD"
        send_byte(8'h4C); // L
        send_byte(8'h4F); // O
        send_byte(8'h41); // A
        send_byte(8'h44); // D

        // Program length = 2 words (little-endian)
        send_byte(8'h02);
        send_byte(8'h00);
        send_byte(8'h00);
        send_byte(8'h00);

        // Word 0 = 0x0500006F
        // Send least-significant byte first.
        send_byte(8'h6F);
        send_byte(8'h00);
        send_byte(8'h00);
        send_byte(8'h05);

        // Word 1 = 0x30200073
        send_byte(8'h73);
        send_byte(8'h00);
        send_byte(8'h20);
        send_byte(8'h30);

        // Wait until both writes have been observed.
        wait (write_count == 2);
        wait (cpu_hold == 1'b0);

        $display("[PASS] Two BRAM writes verified");
        $display("[PASS] CPU released after loading");
        $display("=== LOADER TEST: PASS ===");

        $finish;
    end

    // =====================================================
    // 6. TIMEOUT
    // =====================================================
    initial begin
        #2_000_000;
        $fatal(1, "FAIL: Loader test timeout");
    end

endmodule
