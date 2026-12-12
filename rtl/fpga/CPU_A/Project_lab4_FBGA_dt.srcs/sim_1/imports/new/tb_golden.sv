`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date: 10/07/2026 07:35:53 PM
// Design Name: 
// Module Name: tb_golden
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




module tb_golden;

    logic clk;
    logic reset;

    // ========================================================
    // FPGA MMIO signals
    // ========================================================
    logic [15:0] sw;
    logic [4:0]  btn;
    logic [15:0] led;

    integer f;
    integer i;

    // ========================================================
    // DUT
    // ========================================================

    rv32i_top dut (
        .clk   (clk),
        .reset (reset),

        .sw    (sw),
        .btn   (btn),
        .led   (led)
    );

    // ========================================================
    // CLOCK
    // 10 ns period
    // ========================================================

    always #5 clk = ~clk;

    // ========================================================
    // TEST
    // ========================================================

    initial begin

        clk   = 1'b0;
        reset = 1'b1;

        // MMIO inputs initial state
        sw    = 16'd0;
        btn   = 5'd0;

        $display("");
        $display("==================================================");
        $display("      GOLDEN SIGNATURE - ALU 33 BIT");
        $display("      PROGRAM: sw/alu_ref.hex");
        $display("==================================================");

        // ----------------------------------------------------
        // RESET
        // ----------------------------------------------------

        #12;
        reset = 1'b0;

        // ----------------------------------------------------
        // RUN CPU
        // ----------------------------------------------------

        #3000;

        // ----------------------------------------------------
        // DUMP DATA MEMORY
        // ----------------------------------------------------

        $display("");
        $display("--------------------------------------------------");
        $display("DATA MEMORY");
        $display("--------------------------------------------------");

        f = $fopen("golden_signature.dat", "w");

        if (f == 0) begin
            $display("[ERROR] Cannot open golden_signature.dat");
            $finish;
        end

        for (i = 0; i < 64; i = i + 1) begin

            $display(
                "RAM[%02d] = %08h",
                i,
                dut.Data_MMIO_unit.Data_RAM.RAM[i]
            );

            $fdisplay(
                f,
                "%08h",
                dut.Data_MMIO_unit.Data_RAM.RAM[i]
            );

        end

        $fclose(f);

        // ----------------------------------------------------
        // FINAL MESSAGE
        // ----------------------------------------------------

        $display("");
        $display("--------------------------------------------------");
        $display("GOLDEN SIGNATURE GENERATED");
        $display("File: golden_signature.dat");
        $display("--------------------------------------------------");

        $finish;

    end

endmodule