`timescale 1ns / 1ps

// CPU C / VC707: UART LOAD -> START -> BEQ not-taken + BEQ taken -> STOP.
// Requires CPU C rv32i_top_mmio_demo and its IP modules in the Vivado simulation set.
module tb_perf_branch_cpuC;
    logic clk_p = 1'b0;
    logic clk_n = 1'b1;
    logic reset = 1'b1;
    logic [15:0] sw = '0;
    logic [3:0]  btn = '0;
    logic uart_rx = 1'b1;
    wire  [15:0] led;
    wire uart_tx;

    // The source clock is 200 MHz differential, as on VC707.
    always #2.5 begin
        clk_p = ~clk_p;
        clk_n = ~clk_n;
    end

    rv32i_top_mmio_demo dut (
        .clk_p   (clk_p),
        .clk_n   (clk_n),
        .reset   (reset),
        .sw      (sw),
        .btn     (btn),
        .uart_rx (uart_rx),
        .led     (led),
        .uart_tx (uart_tx)
    );

    // Existing RTL UART_RX was configured with CLOCK_FREQ_HZ=100,000,000.
    // Express serial bits in *receiver clock cycles* to test functionality,
    // even if clk_wiz_0 currently generates a different physical frequency.
    // Check/update UART clock parameters before testing on a real board.
    localparam integer UART_TICKS = 100_000_000 / 115200;

    task automatic send_uart_byte(input logic [7:0] b);
        uart_rx = 1'b0; // start bit
        repeat (UART_TICKS) @(negedge dut.clk_cpu);
        for (int k = 0; k < 8; k++) begin
            uart_rx = b[k]; // least-significant bit first
            repeat (UART_TICKS) @(negedge dut.clk_cpu);
        end
        uart_rx = 1'b1; // stop bit
        repeat (UART_TICKS) @(negedge dut.clk_cpu);
    endtask

    task automatic send_uart_word(input logic [31:0] w);
        for (int k = 0; k < 4; k++)
            send_uart_byte(w[8*k +: 8]); // little-endian loader protocol
    endtask

    logic [31:0] instructions [0:13];

    initial begin
        // RV32I words verified against compiled ELF objdump.
        instructions[0] = 32'h100002b7; // lui t0,0x10000
        instructions[1] = 32'h01428293; // addi t0,t0,20
        instructions[2] = 32'h00100313; // addi t1,zero,1
        instructions[3] = 32'h0062a023; // sw t1,0(t0) -- START
        instructions[4] = 32'h00000413; // addi s0,zero,0
        instructions[5] = 32'h00100493; // addi s1,zero,1
        instructions[6] = 32'h00940863; // beq s0,s1,target -- NOT TAKEN
        instructions[7] = 32'h00140413; // addi s0,s0,1
        instructions[8] = 32'h00940463; // beq s0,s1,target -- TAKEN
        instructions[9] = 32'h06300913; // addi s2,zero,99 -- SKIPPED
        instructions[10] = 32'h00700993; // addi s3,zero,7 -- target
        instructions[11] = 32'h00200313; // addi t1,zero,2
        instructions[12] = 32'h0062a023; // sw t1,0(t0) -- STOP
        instructions[13] = 32'h0000006f; // j done

        repeat (40) @(posedge clk_p);
        reset = 1'b0;
        wait (dut.clk_locked === 1'b1);
        wait (dut.reset_cpu === 1'b0);
        repeat (15) @(negedge dut.clk_cpu);

        $display("[TB] UART LOAD: 14 RV32I words");
        send_uart_byte(8'h4c); // L
        send_uart_byte(8'h4f); // O
        send_uart_byte(8'h41); // A
        send_uart_byte(8'h44); // D
        send_uart_word(32'd14);
        for (int i = 0; i < 14; i++)
            send_uart_word(instructions[i]);

        wait (dut.perf_done === 1'b1);
        @(negedge dut.clk_cpu); // all nonblocking assignments have settled
        $display("[TB] DONE cycle=%0d retired=%0d branch=%0d taken=%0d active=%b",
                 dut.perf_cycle_count, dut.perf_retired_count,
                 dut.perf_branch_count, dut.perf_taken_count, dut.perf_active);

        if (dut.perf_active !== 1'b0)
            $fatal(1, "FAIL: perf_active must be 0 after STOP");
        if (dut.perf_retired_count !== 32'd7)
            $fatal(1, "FAIL: expected 7 retired instructions between markers");
        if (dut.perf_branch_count !== 32'd2)
            $fatal(1, "FAIL: expected 2 conditional branches");
        if (dut.perf_taken_count !== 32'd1)
            $fatal(1, "FAIL: expected 1 taken conditional branch");
        if (dut.perf_cycle_count < dut.perf_retired_count)
            $fatal(1, "FAIL: cycles should not be fewer than retired instructions");

        $display("[TB] PASS: retired=7 branch=2 taken=1; START/STOP interval correct");
        $finish;
    end

    initial begin
        #20_000_000; // 20 ms time-out; UART LOAD takes several ms
        $fatal(1, "TIMEOUT: check UART loading, clock wizard, marker decoding");
    end
endmodule
