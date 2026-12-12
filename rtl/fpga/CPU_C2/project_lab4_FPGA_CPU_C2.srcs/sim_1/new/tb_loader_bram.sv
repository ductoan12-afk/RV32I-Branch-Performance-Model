`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 10/17/2026 03:40:49 PM
// Design Name: Nguyen Duc Toan
// Module Name: tb_loader_bram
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
module tb_loader_bram;

    logic clk;
    logic reset;

    // Gia lap du lieu byte dau ra tu UART_RX
    logic [7:0] rx_data;
    logic       rx_valid;

    // Tin hieu ghi tu Loader
    logic        cpu_hold;
    logic        bram_en;
    logic        bram_we;
    logic [12:0] bram_addr;
    logic [31:0] bram_data;
    logic [31:0] bram_doutb;

    // Tin hieu doc BRAM de kiem tra lai du lieu
    logic [12:0] read_addr;
    logic [31:0] read_data;

    // -----------------------------------------------------
    // Clock 100 MHz
    // -----------------------------------------------------
    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    // -----------------------------------------------------
    // Loader can kiem tra
    // -----------------------------------------------------
    fpga_test_loader #(
        .BRAM_WORDS(8192)
    ) dut_loader (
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

    // -----------------------------------------------------
    // IP Instruction BRAM that cua project
    // Port A: doc lai du lieu de kiem tra
    // Port B: nhan yeu cau ghi tu Loader
    // -----------------------------------------------------
    blk_mem_instruction_mmio u_bram (
        .clka  (clk),
        .ena   (1'b1),
        .wea   (1'b0),
        .addra (read_addr),
        .dina  (32'd0),
        .douta (read_data),

        .clkb  (clk),
        .enb   (bram_en),
        .web   (bram_we),
        .addrb (bram_addr),
        .dinb  (bram_data),
        .doutb (bram_doutb)
    );

    // -----------------------------------------------------
    // Gia lap mot byte da nhan thanh cong tu UART_RX
    // rx_valid = 1 trong mot chu ky clock
    // -----------------------------------------------------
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

    // -----------------------------------------------------
    // Doc mot dia chi BRAM va tra ve du lieu
    // -----------------------------------------------------
    task automatic check_bram_word(
        input logic [12:0] addr,
        input logic [31:0] expected
    );
        begin
            @(negedge clk);
            read_addr = addr;

            // BRAM doc dong bo, cho du chu ky doc
            repeat (2) @(posedge clk);
            #1;

            if (read_data !== expected) begin
                $fatal(1,
                    "[FAIL] BRAM addr=%0d expected=%08h got=%08h",
                    addr, expected, read_data);
            end

            $display(
                "[PASS] BRAM addr=%0d data=%08h",
                addr, read_data);
        end
    endtask

    // -----------------------------------------------------
    // Test sequence
    // -----------------------------------------------------
    initial begin
        reset     = 1'b1;
        rx_data   = 8'h00;
        rx_valid  = 1'b0;
        read_addr = 13'd0;

        repeat (5) @(negedge clk);
        reset = 1'b0;

        // Loader phai giu CPU trong reset khi chua co chuong trinh
        repeat (2) @(negedge clk);

        if (cpu_hold !== 1'b1)
            $fatal(1, "[FAIL] CPU not held before loading");

        $display("=== LOADER + REAL BRAM TEST START ===");

        // Header ASCII "LOAD"
        send_byte(8'h4C);
        send_byte(8'h4F);
        send_byte(8'h41);
        send_byte(8'h44);

        // So luong: 2 tu 32 bit
        send_byte(8'h02);
        send_byte(8'h00);
        send_byte(8'h00);
        send_byte(8'h00);

        // Word 0 = 0x0500006F
        // Truyen byte thap truoc
        send_byte(8'h6F);
        send_byte(8'h00);
        send_byte(8'h00);
        send_byte(8'h05);

        // Word 1 = 0x30200073
        send_byte(8'h73);
        send_byte(8'h00);
        send_byte(8'h20);
        send_byte(8'h30);

        // Doi Loader ghi xong va nha CPU
        wait (cpu_hold == 1'b0);
        repeat (3) @(negedge clk);

        // Doc lai du lieu tu BRAM Port A
        check_bram_word(13'd0, 32'h0500006F);
        check_bram_word(13'd1, 32'h30200073);

        $display("[PASS] Both words were stored in the BRAM IP");
        $display("[PASS] Loader released CPU after loading");
        $display("=== LOADER + REAL BRAM TEST: PASS ===");

        $finish;
    end

    // -----------------------------------------------------
    // Timeout
    // -----------------------------------------------------
    initial begin
        #2_000_000;
        $fatal(1, "[FAIL] Loader + BRAM test timeout");
    end

endmodule
