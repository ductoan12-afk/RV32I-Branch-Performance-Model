`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 10/17/2026 03:44:53 PM
// Design Name: 
// Module Name: tb_uart_loader_bram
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

module tb_uart_loader_bram;

    localparam integer CLOCK_FREQ_HZ = 100_000_000;
    localparam integer BAUD_RATE     = 115200;
    localparam integer CLKS_PER_BIT  =
        (CLOCK_FREQ_HZ + BAUD_RATE / 2) / BAUD_RATE;
    localparam integer BIT_PERIOD_NS = CLKS_PER_BIT * 10;

    logic clk;
    logic reset;

    // Duong UART noi tiep gia lap laptop -> FPGA
    logic uart_rx;

    // UART_RX outputs
    logic [7:0] rx_data;
    logic       rx_valid;
    logic       framing_error;
    logic       rx_busy;

    // Loader outputs
    logic        cpu_hold;
    logic        bram_en;
    logic        bram_we;
    logic [12:0] bram_addr;
    logic [31:0] bram_data;
    logic [31:0] bram_doutb;

    // BRAM readback
    logic        read_en;
    logic [12:0] read_addr;
    logic [31:0] read_data;

    // =====================================================
    // Clock 100 MHz
    // =====================================================
    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    // =====================================================
    // UART RX
    // =====================================================
    UART_RX #(
        .CLOCK_FREQ_HZ (CLOCK_FREQ_HZ),
        .BAUD_RATE     (BAUD_RATE)
    ) UART_RX_unit (
        .clk           (clk),
        .reset         (reset),
        .rx            (uart_rx),
        .rx_data       (rx_data),
        .rx_valid      (rx_valid),
        .framing_error (framing_error),
        .busy          (rx_busy)
    );

    // =====================================================
    // Loader
    // =====================================================
    fpga_test_loader #(
        .BRAM_WORDS (8192)
    ) Test_Loader_unit (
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
    // Real instruction BRAM IP
    // =====================================================
    blk_mem_instruction_mmio Instruction_BRAM (
        // Port A: doc lai de kiem tra
        .clka  (clk),
        .ena   (read_en),
        .wea   (1'b0),
        .addra (read_addr),
        .dina  (32'd0),
        .douta (read_data),

        // Port B: Loader ghi chuong trinh
        .clkb  (clk),
        .enb   (bram_en),
        .web   (bram_we),
        .addrb (bram_addr),
        .dinb  (bram_data),
        .doutb (bram_doutb)
    );

    // =====================================================
    // Gia lap laptop gui UART 8N1
    // =====================================================
    task automatic send_uart_byte(input logic [7:0] data);
        integer i;
        begin
            // Start bit = 0
            @(negedge clk);
            uart_rx = 1'b0;
            #(BIT_PERIOD_NS);

            // 8 data bits, LSB first
            for (i = 0; i < 8; i = i + 1) begin
                uart_rx = data[i];
                #(BIT_PERIOD_NS);
            end

            // Stop bit = 1
            uart_rx = 1'b1;
            #(BIT_PERIOD_NS);
        end
    endtask

    // =====================================================
    // Kiem tra loi framing
    // =====================================================
    always @(posedge clk) begin
        if (!reset && framing_error)
            $fatal(1, "[FAIL] UART framing error");
    end

    // =====================================================
    // Doc mot tu tu BRAM va so sanh
    // =====================================================
    task automatic check_bram_word(
        input logic [12:0] addr,
        input logic [31:0] expected
    );
        begin
            @(negedge clk);
            read_addr = addr;
            read_en   = 1'b1;

            // BRAM read latency = 1 clock cycle;
            // doi du them mot chu ky de kiem tra.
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

    // =====================================================
    // Test
    // =====================================================
    initial begin
        reset     = 1'b1;
        uart_rx   = 1'b1;
        read_en   = 1'b0;
        read_addr = 13'd0;

        repeat (10) @(negedge clk);
        reset = 1'b0;

        // Cho Loader vao trang thai cho LOAD
        repeat (3) @(negedge clk);

        if (cpu_hold !== 1'b1)
            $fatal(1, "[FAIL] CPU not held before loading");

        $display("=== UART + LOADER + BRAM TEST START ===");

        // Header: ASCII "LOAD"
        send_uart_byte(8'h4C); // L
        send_uart_byte(8'h4F); // O
        send_uart_byte(8'h41); // A
        send_uart_byte(8'h44); // D

        // Word count = 2, little-endian
        send_uart_byte(8'h02);
        send_uart_byte(8'h00);
        send_uart_byte(8'h00);
        send_uart_byte(8'h00);

        // Word 0 = 0x0500006F
        send_uart_byte(8'h6F);
        send_uart_byte(8'h00);
        send_uart_byte(8'h00);
        send_uart_byte(8'h05);

        // Word 1 = 0x30200073
        send_uart_byte(8'h73);
        send_uart_byte(8'h00);
        send_uart_byte(8'h20);
        send_uart_byte(8'h30);

        // Doi Loader nap xong va nha CPU
        wait (cpu_hold == 1'b0);
        repeat (3) @(negedge clk);

        // Doc lai tu IP BRAM that
        check_bram_word(13'd0, 32'h0500006F);
        check_bram_word(13'd1, 32'h30200073);

        $display("[PASS] UART RX received the program");
        $display("[PASS] Loader wrote both BRAM words");
        $display("[PASS] CPU released after loading");
        $display("=== UART + LOADER + BRAM TEST: PASS ===");

        $finish;
    end

    // =====================================================
    // Timeout
    // =====================================================
    initial begin
        #5_000_000;
        $fatal(1, "[FAIL] UART + Loader + BRAM timeout");
    end

endmodule
