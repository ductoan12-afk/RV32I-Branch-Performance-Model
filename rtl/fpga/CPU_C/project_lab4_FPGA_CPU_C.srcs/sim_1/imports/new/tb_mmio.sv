`timescale 1ns / 1ps

module tb_mmio;

    logic clk, reset;

    // Write interface
    logic        we;
    logic [31:0] A, wd;
    logic [2:0]  funct3;

    // Synchronous read interface
    logic [31:0] A_read;
    logic [2:0]  funct3_read;
    logic [31:0] RD;

    // FPGA peripherals
    logic [15:0] sw;
    logic [4:0]  btn;
    logic [15:0] led;

    integer pass_count, fail_count;
    integer off;

    logic [31:0] got;
    logic [31:0] expected;

    localparam logic [31:0] BASE_ADDR = 32'h0000_0100;
    localparam logic [31:0] LED_ADDR  = 32'h1000_0000;

    // ========================================================
    // DUT
    // ========================================================
    Data_memory_mmio_fpga dut (
        .clk         (clk),
        .reset       (reset),

        .we          (we),
        .A           (A),
        .wd          (wd),
        .funct3      (funct3),

        .A_read      (A_read),
        .funct3_read (funct3_read),

        .RD          (RD),

        .sw          (sw),
        .btn         (btn),
        .led         (led)
    );

    always #5 clk = ~clk;

    // ========================================================
    // Check one 32-bit result
    // ========================================================
    task automatic check32(
        input string name,
        input logic [31:0] actual,
        input logic [31:0] exp
    );
        begin
            if (actual === exp) begin
                pass_count = pass_count + 1;
                $display(
                    "[PASS] %-32s actual=%08h",
                    name, actual
                );
            end
            else begin
                fail_count = fail_count + 1;
                $display(
                    "[FAIL] %-32s expected=%08h actual=%08h",
                    name, exp, actual
                );
            end
        end
    endtask

    // ========================================================
    // Perform one store operation.
    // The read port is parked away from the RAM address so
    // this task does not intentionally test a collision.
    // ========================================================
    task automatic write_access(
        input logic [31:0] addr,
        input logic [31:0] data,
        input logic [2:0]  store_type
    );
        begin
            @(negedge clk);

            A           = addr;
            wd          = data;
            funct3      = store_type;
            we          = 1'b1;

            A_read      = 32'h2000_0000;
            funct3_read = 3'b010;

            @(posedge clk);
            #1;

            we = 1'b0;
        end
    endtask

    // ========================================================
    // Perform one synchronous load operation.
    // A is set to the same address so the memory/MMIO output
    // mux selects the requested region.
    // ========================================================
    task automatic read_access(
        input  logic [31:0] addr,
        input  logic [2:0]  load_type,
        output logic [31:0] value
    );
        begin
            @(negedge clk);

            A           = addr;
            A_read      = addr;
            funct3_read = load_type;
            we          = 1'b0;

            @(posedge clk);
            #1;

            value = RD;
        end
    endtask

    // ========================================================
    // TEST SEQUENCE
    // ========================================================
    initial begin

        clk         = 1'b0;
        reset       = 1'b1;

        we          = 1'b0;
        A           = 32'd0;
        wd          = 32'd0;
        funct3      = 3'b010;

        A_read      = 32'd0;
        funct3_read = 3'b010;

        sw          = 16'd0;
        btn         = 5'd0;

        pass_count  = 0;
        fail_count  = 0;
        got         = 32'd0;
        expected    = 32'd0;

        $display("");
        $display("================================================");
        $display(" DATA RAM BRAM + MMIO EXTENDED TEST");
        $display("================================================");

        // ----------------------------------------------------
        // TEST 1: RESET LED
        // ----------------------------------------------------
        #12;
        reset = 1'b0;
        #1;

        check32(
            "LED reset",
            {16'd0, led},
            32'h0000_0000
        );

        // ----------------------------------------------------
        // TEST 2: WRITE LED
        // ----------------------------------------------------
        write_access(LED_ADDR, 32'h0000_1234, 3'b010);

        check32(
            "LED SW write",
            {16'd0, led},
            32'h0000_1234
        );

        // Ensure the LED write did not modify RAM word 0.
        check32(
            "LED write preserves RAM[0]",
            dut.Data_RAM.RAM[0],
            32'h00A0_0093
        );

        // ----------------------------------------------------
        // TEST 3: READ SWITCH
        // ----------------------------------------------------
        sw = 16'hA5A5;

        read_access(
            32'h1000_0004,
            3'b010,          // LW
            got
        );

        check32(
            "Read SWITCH",
            got,
            32'h0000_A5A5
        );

        // ----------------------------------------------------
        // TEST 4: READ BUTTON
        // ----------------------------------------------------
        btn = 5'b10101;

        read_access(
            32'h1000_0008,
            3'b010,          // LW
            got
        );

        check32(
            "Read BUTTON",
            got,
            32'h0000_0015
        );

        // ====================================================
        // DATA RAM TESTS
        // ====================================================

        // ----------------------------------------------------
        // TEST 5: SW followed by LW
        // ----------------------------------------------------
        write_access(
            BASE_ADDR,
            32'hDEAD_BEEF,
            3'b010           // SW
        );

        read_access(
            BASE_ADDR,
            3'b010,          // LW
            got
        );

        check32(
            "SW then LW",
            got,
            32'hDEAD_BEEF
        );

        // ----------------------------------------------------
        // TEST 6: LOAD SIGN EXTENSION
        // Word bytes, from highest to lowest:
        // 80 FF 7F 01
        // ----------------------------------------------------
        write_access(
            BASE_ADDR,
            32'h80FF_7F01,
            3'b010           // SW
        );

        read_access(BASE_ADDR + 32'd0, 3'b000, got);
        check32("LB offset 0", got, 32'h0000_0001);

        read_access(BASE_ADDR + 32'd1, 3'b000, got);
        check32("LB offset 1", got, 32'h0000_007F);

        read_access(BASE_ADDR + 32'd2, 3'b000, got);
        check32("LB offset 2 sign", got, 32'hFFFF_FFFF);

        read_access(BASE_ADDR + 32'd3, 3'b000, got);
        check32("LB offset 3 sign", got, 32'hFFFF_FF80);

        // ----------------------------------------------------
        // TEST 7: LOAD ZERO EXTENSION
        // ----------------------------------------------------
        read_access(BASE_ADDR + 32'd2, 3'b100, got);
        check32("LBU offset 2", got, 32'h0000_00FF);

        read_access(BASE_ADDR + 32'd3, 3'b100, got);
        check32("LBU offset 3", got, 32'h0000_0080);

        // ----------------------------------------------------
        // TEST 8: HALFWORD LOADS
        // ----------------------------------------------------
        read_access(BASE_ADDR + 32'd0, 3'b001, got);
        check32("LH lower half", got, 32'h0000_7F01);

        read_access(BASE_ADDR + 32'd2, 3'b001, got);
        check32("LH upper half sign", got, 32'hFFFF_80FF);

        read_access(BASE_ADDR + 32'd0, 3'b101, got);
        check32("LHU lower half", got, 32'h0000_7F01);

        read_access(BASE_ADDR + 32'd2, 3'b101, got);
        check32("LHU upper half", got, 32'h0000_80FF);

        // ====================================================
        // TEST 9: SB INTO EACH BYTE OF THE WORD
        // ====================================================
        for (off = 0; off < 4; off = off + 1) begin

            // Restore baseline word before each SB test.
            write_access(
                BASE_ADDR,
                32'h1122_3344,
                3'b010           // SW
            );

            // Store byte AA at BASE_ADDR + offset.
            write_access(
                BASE_ADDR + off,
                32'h0000_00AA,
                3'b000           // SB
            );

            read_access(
                BASE_ADDR,
                3'b010,          // LW
                got
            );

            case (off)
                0: expected = 32'h1122_33AA;
                1: expected = 32'h1122_AA44;
                2: expected = 32'h11AA_3344;
                3: expected = 32'hAA22_3344;
                default: expected = 32'hXXXX_XXXX;
            endcase

            check32(
                $sformatf("SB byte offset %0d", off),
                got,
                expected
            );
        end

        // ====================================================
        // TEST 10: SH INTO LOWER HALFWORD
        // ====================================================
        write_access(BASE_ADDR, 32'h1122_3344, 3'b010);

        write_access(
            BASE_ADDR,
            32'h0000_BEEF,
            3'b001               // SH
        );

        read_access(BASE_ADDR, 3'b010, got);

        check32(
            "SH lower half",
            got,
            32'h1122_BEEF
        );

        // ====================================================
        // TEST 11: SH INTO UPPER HALFWORD
        // ====================================================
        write_access(BASE_ADDR, 32'h1122_3344, 3'b010);

        write_access(
            BASE_ADDR + 32'd2,
            32'h0000_BEEF,
            3'b001               // SH
        );

        read_access(BASE_ADDR, 3'b010, got);

        check32(
            "SH upper half",
            got,
            32'hBEEF_3344
        );

        // ====================================================
        // TEST 12: STORE/LOAD COLLISION - FULL WORD
        //
        // Models a store in MEM while the following load
        // supplies its read address from EX at the same edge.
        // ====================================================
        @(negedge clk);

        A           = BASE_ADDR;
        wd          = 32'hCAFE_1234;
        funct3      = 3'b010;       // SW
        we          = 1'b1;

        A_read      = BASE_ADDR;
        funct3_read = 3'b010;       // LW

        @(posedge clk);
        #1;

        got = RD;
        we  = 1'b0;

        check32(
            "Same-edge SW/LW forwarding",
            got,
            32'hCAFE_1234
        );

        // ====================================================
        // TEST 13: STORE/LOAD COLLISION - BYTE
        // ====================================================
        write_access(BASE_ADDR, 32'h1122_3344, 3'b010);

        @(negedge clk);

        // Store AA into byte 1.
        A           = BASE_ADDR + 32'd1;
        wd          = 32'h0000_00AA;
        funct3      = 3'b000;       // SB
        we          = 1'b1;

        // Read the complete word at the same edge.
        A_read      = BASE_ADDR;
        funct3_read = 3'b010;       // LW

        @(posedge clk);
        #1;

        got = RD;
        we  = 1'b0;

        check32(
            "Same-edge SB/LW forwarding",
            got,
            32'h1122_AA44
        );

        // ----------------------------------------------------
        // TEST 14: INVALID ADDRESS
        // ----------------------------------------------------
                // ====================================================
        // TEST 14: RAM MUST NOT BE WRITTEN DURING RESET
        // ====================================================
        $display("");
        $display("========== RAM RESET PROTECTION TEST ==========");

        // Establish a known value in RAM word 64.
        write_access(
            BASE_ADDR,
            32'h1357_9BDF,
            3'b010               // SW
        );

        check32(
            "RAM baseline before reset",
            dut.Data_RAM.RAM[64],
            32'h1357_9BDF
        );

        // Assert reset and request a conflicting RAM write
        // before the next rising clock edge.
        @(negedge clk);

        A           = BASE_ADDR;
        wd          = 32'hDEAD_BEEF;
        funct3      = 3'b010;     // SW
        A_read      = BASE_ADDR;
        funct3_read = 3'b010;     // LW
        we          = 1'b1;
        reset       = 1'b1;

        @(posedge clk);
        #1;

        // RAM must retain its previous value during reset.
        check32(
            "RAM preserved during reset",
            dut.Data_RAM.RAM[64],
            32'h1357_9BDF
        );

        // Stop writing before releasing reset.
        we = 1'b0;

        @(negedge clk);
        reset = 1'b0;

        // Verify that the original value is still readable.
        read_access(
            BASE_ADDR,
            3'b010,               // LW
            got
        );

        check32(
            "RAM readback after reset",
            got,
            32'h1357_9BDF
        );
        $finish;

    end

endmodule