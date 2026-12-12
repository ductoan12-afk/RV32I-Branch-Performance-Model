`timescale 1ns / 1ps

module tb_UART_TX;

    localparam integer CLOCK_FREQ_HZ = 100_000_000;
    localparam integer BAUD_RATE     = 115200;

    localparam integer CLK_PERIOD_NS = 10;
    localparam integer CLKS_PER_BIT =
        (CLOCK_FREQ_HZ + BAUD_RATE / 2) / BAUD_RATE;

    localparam integer BIT_PERIOD_NS =
        CLKS_PER_BIT * CLK_PERIOD_NS;

    logic clk;
    logic reset;
    logic tx_start;
    logic [7:0] tx_data;

    logic tx;
    logic busy;

    integer i;

    // Clock 100 MHz: chu ky 10 ns
    initial clk = 1'b0;
    always #(CLK_PERIOD_NS / 2) clk = ~clk;

    // Module can kiem tra
    UART_TX #(
        .CLOCK_FREQ_HZ(CLOCK_FREQ_HZ),
        .BAUD_RATE(BAUD_RATE)
    ) dut (
        .clk      (clk),
        .reset    (reset),
        .tx_start (tx_start),
        .tx_data  (tx_data),
        .tx       (tx),
        .busy     (busy)
    );

    initial begin
        reset    = 1'b1;
        tx_start = 1'b0;
        tx_data  = 8'h00;

        // Reset trong 5 chu ky clock
        repeat (5) @(posedge clk);

        @(negedge clk);
        reset = 1'b0;

        // Cho UART on dinh
        repeat (2) @(posedge clk);

        // Yeu cau gui ky tu H = 0x48
        @(negedge clk);
        tx_data  = 8'h48;
        tx_start = 1'b1;

        // Cho den khi start bit bat dau
        @(negedge tx);
        tx_start = 1'b0;

        $display("[INFO] Start transmitting 0x48");
        $display("[INFO] CLKS_PER_BIT = %0d", CLKS_PER_BIT);
        $display("[INFO] BIT_PERIOD_NS = %0d ns", BIT_PERIOD_NS);

        // Kiem tra giua start bit
        #(BIT_PERIOD_NS / 2);

        if (tx !== 1'b0)
            $fatal(1, "[FAIL] Start bit is not 0");

        // Kiem tra 8 bit du lieu, LSB-first
        for (i = 0; i < 8; i = i + 1) begin
            #(BIT_PERIOD_NS);

            if (tx !== tx_data[i]) begin
                $fatal(
                    1,
                    "[FAIL] Data bit %0d: expected %b, got %b",
                    i, tx_data[i], tx
                );
            end
            else begin
                $display(
                    "[PASS] Data bit %0d = %b",
                    i, tx
                );
            end
        end

        // Kiem tra stop bit
        #(BIT_PERIOD_NS);

        if (tx !== 1'b1)
            $fatal(1, "[FAIL] Stop bit is not 1");

        $display("[PASS] Stop bit = 1");

        // Cho UART ket thuc ca khung truyen
        wait (busy == 1'b0);

        if (tx !== 1'b1)
            $fatal(1, "[FAIL] TX is not idle-high after transmission");

        $display("[PASS] UART returned to IDLE");
        $display("UART TX TEST: PASS");

        $finish;
    end

    // Tranh testbench treo vo han neu co loi
    initial begin
        #200000;
        $fatal(1, "[FAIL] Simulation timeout");
    end

endmodule