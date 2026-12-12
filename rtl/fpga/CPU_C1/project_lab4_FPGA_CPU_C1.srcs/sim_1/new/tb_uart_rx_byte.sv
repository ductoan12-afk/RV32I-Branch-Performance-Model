`timescale 1ns / 1ps

module tb_uart_rx_byte;

    // =====================================================
    // 1. CLOCK AND UART CONFIGURATION
    // =====================================================
    localparam integer CLOCK_FREQ_HZ = 100_000_000;
    localparam integer BAUD_RATE     = 115200;

    localparam integer CLKS_PER_BIT =
        (CLOCK_FREQ_HZ + BAUD_RATE / 2) / BAUD_RATE;

    // Clock 100 MHz => chu ky 10 ns
    localparam integer BIT_PERIOD_NS = CLKS_PER_BIT * 10;

    logic clk;
    logic reset;
    logic rx;

    logic [7:0] rx_data;
    logic       rx_valid;
    logic       framing_error;
    logic       busy;

    integer rx_count;

    logic [7:0] expected [0:2];

    // =====================================================
    // 2. UART_RX DUT
    // =====================================================
    UART_RX #(
        .CLOCK_FREQ_HZ(CLOCK_FREQ_HZ),
        .BAUD_RATE(BAUD_RATE)
    ) dut (
        .clk           (clk),
        .reset         (reset),
        .rx            (rx),
        .rx_data       (rx_data),
        .rx_valid      (rx_valid),
        .framing_error (framing_error),
        .busy          (busy)
    );

    // =====================================================
    // 3. 100 MHz CLOCK
    // =====================================================
    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    // =====================================================
    // 4. LAPTOP SIMULATION: SEND ONE UART BYTE (8N1)
    // =====================================================
    task automatic send_uart_byte(input logic [7:0] data);
        integer i;
        begin
            // START bit
            @(negedge clk);
            rx = 1'b0;
            #(BIT_PERIOD_NS);

            // 8 data bits, LSB first
            for (i = 0; i < 8; i = i + 1) begin
                rx = data[i];
                #(BIT_PERIOD_NS);
            end

            // STOP bit
            rx = 1'b1;
            #(BIT_PERIOD_NS);
        end
    endtask

    // =====================================================
    // 5. CHECK RECEIVED DATA
    // =====================================================
    always @(posedge clk) begin
        if (!reset) begin

            if (framing_error) begin
                $fatal(1,
                    "FAIL: framing_error detected!");
            end

            if (rx_valid) begin
                if (rx_count >= 3) begin
                    $fatal(1,
                        "FAIL: received too many bytes!");
                end

                if (rx_data !== expected[rx_count]) begin
                    $fatal(1,
                        "FAIL: byte %0d, expected=%02h, got=%02h",
                        rx_count,
                        expected[rx_count],
                        rx_data
                    );
                end

                $display(
                    "[PASS] RX byte %0d = 0x%02h",
                    rx_count,
                    rx_data
                );

                rx_count = rx_count + 1;
            end
        end
    end

    // =====================================================
    // 6. TEST SEQUENCE
    // =====================================================
    initial begin
        reset    = 1'b1;
        rx       = 1'b1;
        rx_count = 0;

        expected[0] = 8'h55;
        expected[1] = 8'hA3;
        expected[2] = 8'h00;

        repeat (10) @(posedge clk);
        @(negedge clk);
        reset = 1'b0;

        repeat (5) @(posedge clk);

        $display("=== UART RX TEST START ===");

        send_uart_byte(8'h55);
        send_uart_byte(8'hA3);
        send_uart_byte(8'h00);

        // Doi RX xac nhan du 3 byte
        wait (rx_count == 3);

        $display("=== UART RX BYTE TEST: PASS ===");
        $finish;
    end

    // =====================================================
    // 7. TIMEOUT
    // =====================================================
    initial begin
        #1_000_000;
        $fatal(1, "FAIL: UART RX test timeout!");
    end

endmodule