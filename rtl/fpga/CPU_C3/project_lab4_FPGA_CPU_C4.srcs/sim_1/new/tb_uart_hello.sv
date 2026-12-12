`timescale 1ns / 1ps

module tb_uart_hello;

    // ========================================================
    // UART CONFIGURATION
    // ========================================================
    localparam integer CLOCK_FREQ_HZ = 100_000_000;
    localparam integer BAUD_RATE     = 115200;

    localparam integer CLKS_PER_BIT =
        (CLOCK_FREQ_HZ + BAUD_RATE / 2) / BAUD_RATE;

    localparam integer BIT_PERIOD_NS = CLKS_PER_BIT * 10;

    // ========================================================
    // VC707 TOP-LEVEL SIGNALS
    // ========================================================
    logic clk_p;
    wire  clk_n;
    logic reset;

    logic [7:0] gpio_dip_sw;

    logic gpio_btn_n;
    logic gpio_btn_e;
    logic gpio_btn_s;
    logic gpio_btn_w;

    wire [7:0] gpio_led;
    wire       uart_tx;

    integer rx_count;

    // ========================================================
    // DIFFERENTIAL 200 MHz REFERENCE CLOCK
    // Period = 5 ns
    // ========================================================
    initial clk_p = 1'b0;

    always #2.5 clk_p = ~clk_p;

    assign clk_n = ~clk_p;

    // ========================================================
    // DEVICE UNDER TEST: COMPLETE VC707 WRAPPER
    // ========================================================
    rv32i_top_mmio_demo_vc707 dut (
        .sysclk_p    (clk_p),
        .sysclk_n    (clk_n),
        .cpu_reset   (reset),

        .gpio_dip_sw (gpio_dip_sw),

        .gpio_btn_n  (gpio_btn_n),
        .gpio_btn_e  (gpio_btn_e),
        .gpio_btn_s  (gpio_btn_s),
        .gpio_btn_w  (gpio_btn_w),

        .gpio_led    (gpio_led),
        .uart_tx     (uart_tx)
    );

    // ========================================================
    // UART RECEIVER / BYTE CHECKER
    //
    // Wait for start bit, sample 8 data bits LSB-first,
    // then check the stop bit.
    //
    // Print the actual received byte before reporting mismatch.
    // ========================================================
    task automatic check_uart_byte(
        input logic [7:0] expected,
        input integer byte_index
    );

        integer bit_number;
        logic [7:0] received;

        begin
            received = 8'h00;

            // Wait for the beginning of the UART frame.
            @(negedge uart_tx);

            // Sample the center of the start bit.
            #(BIT_PERIOD_NS / 2);

            if (uart_tx !== 1'b0) begin
                $fatal(
                    1,
                    "[FAIL] Byte %0d: invalid start bit",
                    byte_index
                );
            end

            // Sample 8 data bits, least significant bit first.
            for (
                bit_number = 0;
                bit_number < 8;
                bit_number = bit_number + 1
            ) begin
                #(BIT_PERIOD_NS);
                received[bit_number] = uart_tx;
            end

            // Sample the center of the stop bit.
            #(BIT_PERIOD_NS);

            // Show actual data even if the byte is incorrect.
            $display(
                "[INFO] Byte %0d: received=0x%02X, expected=0x%02X",
                byte_index,
                received,
                expected
            );

            if (uart_tx !== 1'b1) begin
                $fatal(
                    1,
                    "[FAIL] Byte %0d: invalid stop bit",
                    byte_index
                );
            end

            if (received !== expected) begin
                $fatal(
                    1,
                    "[FAIL] UART byte %0d mismatch: received=0x%02X, expected=0x%02X",
                    byte_index,
                    received,
                    expected
                );
            end

            $display(
                "[PASS] UART byte %0d = 0x%02X",
                byte_index,
                received
            );

            rx_count = rx_count + 1;
        end

    endtask

    // ========================================================
    // MAIN TEST
    // ========================================================
    initial begin

        reset = 1'b1;

        gpio_dip_sw = 8'd0;

        gpio_btn_n = 1'b0;
        gpio_btn_e = 1'b0;
        gpio_btn_s = 1'b0;
        gpio_btn_w = 1'b0;

        rx_count = 0;

        // Allow the clock wizard and reset synchronizer to start.
        #200;
        reset = 1'b0;

        $display("--------------------------------------------");
        $display("[INFO] UART Hello World integration test");
        $display("[INFO] DUT: rv32i_top_mmio_demo_vc707");
        $display("[INFO] Expected string: HELLO followed by CR/LF");
        $display("[INFO] Expected bit period: %0d ns", BIT_PERIOD_NS);
        $display("--------------------------------------------");

        // H E L L O CR LF
        check_uart_byte(8'h48, 0);
        check_uart_byte(8'h45, 1);
        check_uart_byte(8'h4C, 2);
        check_uart_byte(8'h4C, 3);
        check_uart_byte(8'h4F, 4);
        check_uart_byte(8'h0D, 5);
        check_uart_byte(8'h0A, 6);

        // Check that UART has returned to idle-high.
        #(2 * BIT_PERIOD_NS);

        if (uart_tx !== 1'b1) begin
            $fatal(1, "[FAIL] UART TX did not return to idle-high");
        end

        if (rx_count != 7) begin
            $fatal(
                1,
                "[FAIL] Expected 7 bytes, checked %0d",
                rx_count
            );
        end

        $display("--------------------------------------------");
        $display("UART HELLO WORLD TEST: PASS (7 bytes)");
        $display("--------------------------------------------");

        $finish;

    end

    // ========================================================
    // GLOBAL TIMEOUT
    // ========================================================
    initial begin
        #2_000_000;

        $fatal(
            1,
            "[FAIL] UART Hello World simulation timeout"
        );
    end

endmodule