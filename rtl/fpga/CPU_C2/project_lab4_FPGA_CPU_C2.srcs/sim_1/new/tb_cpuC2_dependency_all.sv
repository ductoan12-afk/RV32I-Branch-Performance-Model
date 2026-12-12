`timescale 1ns / 1ps

module tb_cpuC2_dependency_all;

    // =====================================================
    // 1. CLOCK AND RESET
    // =====================================================

    logic clk;
    logic cpu_reset;
    logic dmem_reset;

    initial clk = 1'b0;
    always #5 clk = ~clk;

    localparam logic [31:0] NOP = 32'h00000013;
    localparam integer IMEM_WORDS = 128;

    // =====================================================
    // 2. SYNCHRONOUS INSTRUCTION BRAM MODEL
    // Matches the FPGA instruction BRAM behavior used by
    // tb_cpuC_dependency_all: address sampled at posedge;
    // output held while StallF is asserted.
    // =====================================================

    logic [31:0] IMEM [0:IMEM_WORDS-1];
    logic [31:0] InstrF;

    logic [31:0] PCF;
    logic [31:0] PCNextF;
    logic        StallF;

    integer i;

    initial begin
        InstrF = NOP;
        for (i = 0; i < IMEM_WORDS; i = i + 1)
            IMEM[i] = NOP;
    end

    always @(posedge clk) begin
        if (!StallF) begin
            if (PCF[14:2] < IMEM_WORDS)
                InstrF <= IMEM[PCF[8:2]];
            else
                InstrF <= NOP;
        end
    end

    // =====================================================
    // 3. RV32I INSTRUCTION ENCODERS
    // =====================================================

    function automatic [31:0] enc_addi(
        input logic [4:0] rd,
        input logic [4:0] rs1,
        input logic [11:0] imm
    );
        enc_addi = {imm, rs1, 3'b000, rd, 7'b0010011};
    endfunction

    function automatic [31:0] enc_add(
        input logic [4:0] rd,
        input logic [4:0] rs1,
        input logic [4:0] rs2
    );
        enc_add = {
            7'b0000000, rs2, rs1,
            3'b000, rd, 7'b0110011
        };
    endfunction

    function automatic [31:0] enc_lw(
        input logic [4:0] rd,
        input logic [4:0] rs1,
        input logic [11:0] imm
    );
        enc_lw = {imm, rs1, 3'b010, rd, 7'b0000011};
    endfunction

    function automatic [31:0] enc_beq(
        input logic [4:0] rs1,
        input logic [4:0] rs2,
        input logic [12:0] imm
    );
        enc_beq = {
            imm[12],
            imm[10:5],
            rs2,
            rs1,
            3'b000,
            imm[4:1],
            imm[11],
            7'b1100011
        };
    endfunction

    // =====================================================
    // 4. FPGA DATA MEMORY
    // Uses the same Data_memory_fpga and loader interface
    // as the existing CPU C RS1 dependency testbench.
    // =====================================================

    logic loader_we;
    logic [12:0] loader_addr;
    logic [31:0] loader_data;

    logic [31:0] ALUresultM;
    logic [31:0] WriteDataM;
    logic        mem_writeM;
    logic [31:0] ReadDataM;

    logic [31:0] ALUResultE;
    logic [2:0]  funct3E;
    logic [2:0]  funct3M;

    Data_memory_fpga dmem (
        .clk         (clk),
        .reset       (dmem_reset),
        .we          (mem_writeM),
        .A           (ALUresultM),
        .wd          (WriteDataM),
        .funct3      (funct3M),
        .A_read      (ALUResultE),
        .funct3_read (funct3E),
        .loader_we   (loader_we),
        .loader_addr (loader_addr),
        .loader_data (loader_data),
        .RD          (ReadDataM)
    );

    // =====================================================
    // 5. CONTROLLER SIGNALS
    // =====================================================

    logic regwriteD;
    logic [1:0] result_srcD;
    logic memwriteD;
    logic jumpD;
    logic branchD;
    logic [3:0] ALUcontrolD;
    logic alu_srcD;
    logic [2:0] ImmSrcD;

    logic EqualD;
    logic LessSignedD;
    logic LessUnsignedD;

    logic BranchTakenD;
    logic PCSrcD;
    logic PCSrcE;

    logic ZeroE;
    logic LessE;
    logic branchE;
    logic jumpE;

    logic [31:0] InstrD;

    // FPGA datapath monitoring outputs.
    logic [31:0] PCPlus4W_mon;
    logic BranchResolvedD_mon;
    logic BranchTakenD_mon;
    logic [1:0] StallCyclesW_mon;

    // =====================================================
    // 6. CPU C2 FPGA DATAPATH
    // =====================================================

    riscv_pipelined dp (
        .clk         (clk),
        .reset       (cpu_reset),
        .PCSrc       (PCSrcE),
        .PCSrcD      (PCSrcD),
        .PCF         (PCF),
        .PCNextF     (PCNextF),
        .InstrF      (InstrF),
        .StallF      (StallF),
        .ALUresultM  (ALUresultM),
        .WriteDataM  (WriteDataM),
        .mem_writeM  (mem_writeM),
        .ReadDataM   (ReadDataM),
        .regwriteD   (regwriteD),
        .result_srcD (result_srcD),
        .memwriteD   (memwriteD),
        .jumpD       (jumpD),
        .branchD     (branchD),
        .ALUcontrolD (ALUcontrolD),
        .alu_srcD    (alu_srcD),
        .ImmSrcD     (ImmSrcD),
        .InstrD      (InstrD),
        .ZeroE       (ZeroE),
        .LessE       (LessE),
        .ALUResultE  (ALUResultE),
        .branchE     (branchE),
        .jumpE       (jumpE),
        .funct3E     (funct3E),
        .funct3M     (funct3M),
        .EqualD        (EqualD),
        .LessSignedD   (LessSignedD),
        .LessUnsignedD (LessUnsignedD),
        .PCPlus4W_mon        (PCPlus4W_mon),
        .BranchResolvedD_mon (BranchResolvedD_mon),
        .BranchTakenD_mon    (BranchTakenD_mon),
        .StallCyclesW_mon     (StallCyclesW_mon)
    );

    // =====================================================
    // 7. CPU C2 CONTROLLER
    // =====================================================

    Controller ctrl (
        .opcode        (InstrD[6:0]),
        .funct3D       (InstrD[14:12]),
        .funct7        (InstrD[30]),
        .EqualD        (EqualD),
        .LessSignedD   (LessSignedD),
        .LessUnsignedD (LessUnsignedD),
        .jumpE         (jumpE),
        .regwriteD     (regwriteD),
        .ImmSrcD       (ImmSrcD),
        .alu_srcD      (alu_srcD),
        .memwriteD     (memwriteD),
        .result_srcD   (result_srcD),
        .branchD       (branchD),
        .jumpD         (jumpD),
        .ALUcontrolD   (ALUcontrolD),
        .BranchTakenD  (BranchTakenD),
        .PCSrcD        (PCSrcD),
        .PCSrcE        (PCSrcE)
    );

    // =====================================================
    // 8. TEST SUMMARY
    // =====================================================

    integer total_pass;

    // =====================================================
    // 9. RS1/RS2 DEPENDENCY TEST TASK
    //
    // The producer writes x5; BEQ consumes x5 as RS1 or RS2.
    // =====================================================

    task automatic run_case(
        input logic use_rs2,
        input logic is_load,
        input integer distance,
        input logic expect_taken
    );

        integer j;
        integer branch_idx;
        integer timeout_count;
        integer stall_cycles;
        integer expected_stall;

        logic resolved;

        logic [31:0] expected_value;
        logic [31:0] branch_instruction;
        logic [31:0] fallthrough_instruction;
        logic [31:0] target_instruction;

        logic [31:0] captured_branch_pc;
        logic [31:0] captured_target_pc;
        logic [31:0] captured_next_pc;

        logic [1:0] expected_forward;

        logic [1:0] captured_forwardA;
        logic [1:0] captured_forwardB;

        logic [31:0] captured_src1;
        logic [31:0] captured_src2;

        logic captured_equal;
        logic captured_taken;
        logic captured_redirect;
        logic captured_resolved;
        logic captured_flushD;
        logic captured_flushE;

        begin

            if ((distance < 0) || (distance > 2))
                $fatal(1, "Invalid dependency distance");

            // -------------------------------------------------
            // A. RESET CPU
            // -------------------------------------------------

            $display("START RS%0d load=%0d distance=%0d taken=%0d", use_rs2 ? 2 : 1, is_load, distance, expect_taken);
            @(negedge clk);

            cpu_reset  = 1'b1;
            dmem_reset = 1'b1;
            loader_we  = 1'b0;

            // -------------------------------------------------
            // B. CLEAR INSTRUCTION MEMORY
            // -------------------------------------------------

            for (j = 0; j < IMEM_WORDS; j = j + 1)
                IMEM[j] = NOP;

            expected_value = expect_taken ? 32'd0 : 32'd1;

            // -------------------------------------------------
            // C. PRODUCER INSTRUCTION AT ADDRESS 0x10
            // -------------------------------------------------

            if (is_load) begin

                // LW x5, 0(x0)
                IMEM[4] = enc_lw(5'd5, 5'd0, 12'd0);

            end
            else begin

                // Initialize x1 to 0 (Taken) or 1 (Not Taken).
                IMEM[0] = enc_addi(
                    5'd1, 5'd0,
                    expect_taken ? 12'd0 : 12'd1
                );

                // ADD x5, x1, x0
                IMEM[4] = enc_add(5'd5, 5'd1, 5'd0);

            end

            // -------------------------------------------------
            // D. BRANCH POSITION AND CONTROL-FLOW INSTRUCTIONS
            // -------------------------------------------------

            branch_idx = 5 + distance;

            // Select operand under test; the other operand is x0.
            branch_instruction = enc_beq(
                use_rs2 ? 5'd0 : 5'd5,
                use_rs2 ? 5'd5 : 5'd0,
                13'd12
            );

            fallthrough_instruction = enc_addi(
                5'd6, 5'd0, 12'd6
            );

            target_instruction = enc_addi(
                5'd7, 5'd0, 12'd7
            );

            // Branch target = branch PC + 12.
            IMEM[branch_idx]     = branch_instruction;
            IMEM[branch_idx + 1] = fallthrough_instruction;
            IMEM[branch_idx + 2] = enc_addi(
                5'd8, 5'd0, 12'd8
            );
            IMEM[branch_idx + 3] = target_instruction;

            // -------------------------------------------------
            // E. WAIT WITH CPU RESET ASSERTED
            // -------------------------------------------------

            repeat (3) @(posedge clk);

            // -------------------------------------------------
            // F. LOAD DATA RAM WORD 0
            // -------------------------------------------------

            @(negedge clk);

            dmem_reset = 1'b0;
            loader_addr = 13'd0;
            loader_data = expected_value;
            loader_we = 1'b1;

            @(posedge clk);
            #1;

            @(negedge clk);

            loader_we = 1'b0;
            cpu_reset = 1'b0;

            // -------------------------------------------------
            // G. EXPECTED C2 FORWARDING
            // 00 = RF, 01 = WB, 10 = EX, 11 = unused
            // -------------------------------------------------

            // Only an adjacent ALU producer can forward from EX.
            if (!is_load && distance == 0)
                expected_forward = 2'b10;
            else
                expected_forward = 2'b01;

            case (distance)
                0: expected_stall = is_load ? 2 : 0;
                1: expected_stall = 1;
                2: expected_stall = 0;
                default: $fatal(1, "Invalid distance");
            endcase

            stall_cycles = 0;
            timeout_count = 0;
            resolved = 1'b0;

            captured_forwardA = 2'bxx;
            captured_forwardB = 2'bxx;

            captured_src1 = 32'hxxxxxxxx;
            captured_src2 = 32'hxxxxxxxx;

            captured_equal = 1'bx;
            captured_taken = 1'bx;
            captured_redirect = 1'bx;
            captured_resolved = 1'bx;
            captured_flushD = 1'bx;
            captured_flushE = 1'bx;

            captured_branch_pc = 32'hxxxxxxxx;
            captured_target_pc = 32'hxxxxxxxx;
            captured_next_pc = 32'hxxxxxxxx;

            // -------------------------------------------------
            // H. WAIT FOR VALID BRANCH RESOLUTION AT ID
            // -------------------------------------------------

            while (!resolved && timeout_count < 150) begin

                @(negedge clk);
                #1;

                if ((InstrD === branch_instruction) &&
                    (branchD === 1'b1)) begin

                    // Count stalls only while the actual BEQ
                    // is held in ID due to this dependency.
                    if (dp.StallD === 1'b1) begin
                        stall_cycles = stall_cycles + 1;
                        if (StallF !== 1'b1 || dp.FlushE !== 1'b1 ||
                            dp.FlushD !== 1'b0 || dp.PCSrcD_Valid !== 1'b0 ||
                            BranchResolvedD_mon !== 1'b0)
                            $fatal(1, "FAIL: Incorrect stall/flush/redirect during dependency hold");
                    end

                    // Sample branch operands when branch is valid.
                    if (BranchResolvedD_mon === 1'b1) begin

                        resolved = 1'b1;

                        captured_forwardA = dp.ForwardA_D;
                        captured_forwardB = dp.ForwardB_D;

                        captured_src1 = dp.Src1D;
                        captured_src2 = dp.Src2D;

                        captured_equal = EqualD;
                        captured_taken = BranchTakenD;
                        captured_redirect = dp.PCSrcD_Valid;
                        captured_resolved = BranchResolvedD_mon;

                        captured_flushD = dp.FlushD;
                        captured_flushE = dp.FlushE;

                        captured_branch_pc = dp.PCD;
                        captured_target_pc = dp.PCTargetD;
                        captured_next_pc = PCNextF;

                    end
                end

                timeout_count = timeout_count + 1;

            end

            // -------------------------------------------------
            // I. CHECK THAT BRANCH WAS RESOLVED
            // -------------------------------------------------

            if (!resolved)
                $fatal(1, "FAIL: Branch resolution timeout");

            if (captured_branch_pc !== (branch_idx * 4))
                $fatal(1, "FAIL: Branch PC mismatch");

            if (captured_resolved !== 1'b1)
                $fatal(1, "FAIL: Branch was not validly resolved");

            // -------------------------------------------------
            // J. CHECK FORWARDING AND BOTH OPERANDS
            // -------------------------------------------------

            if (captured_forwardA !== (use_rs2 ? 2'b00 : expected_forward))
                $fatal(1, "FAIL: Incorrect ForwardA_D");
            if (captured_forwardB !== (use_rs2 ? expected_forward : 2'b00))
                $fatal(1, "FAIL: Incorrect ForwardB_D");
            if (captured_src1 !== (use_rs2 ? 32'd0 : expected_value))
                $fatal(1, "FAIL: Incorrect branch operand RS1");
            if (captured_src2 !== (use_rs2 ? expected_value : 32'd0))
                $fatal(1, "FAIL: Incorrect branch operand RS2");

            // -------------------------------------------------
            // K. CHECK COMPARATOR AND BRANCH OUTCOME
            // -------------------------------------------------

            if (captured_equal !== expect_taken)
                $fatal(1, "FAIL: EqualD mismatch");

            if (captured_taken !== expect_taken)
                $fatal(1, "FAIL: BranchTakenD mismatch");

            if (captured_redirect !== expect_taken)
                $fatal(1, "FAIL: PCSrcD_Valid mismatch");

            // -------------------------------------------------
            // L. CHECK DEPENDENCY STALL
            // -------------------------------------------------

            if (stall_cycles != expected_stall)
                $fatal(1, "FAIL: Dependency stalls actual=%0d expected=%0d",
                       stall_cycles, expected_stall);

            // -------------------------------------------------
            // M. CHECK FLUSH BEHAVIOR
            // -------------------------------------------------

            if (captured_flushD !== expect_taken)
                $fatal(1, "FAIL: FlushD does not match branch outcome");

            if (captured_flushE !== 1'b0)
                $fatal(1, "FAIL: Unexpected FlushE at branch resolution");

            // No EX-stage jump is present in these programs.
            if (PCSrcE !== 1'b0)
                $fatal(1, "FAIL: Unexpected EX redirect");

            // -------------------------------------------------
            // N. DISPLAY RESULT
            // -------------------------------------------------

            $display("");
            $display("========================================");
            $display("CPU C2 - RS%0d DEPENDENCY TEST", use_rs2 ? 2 : 1);

            if (is_load)
                $display("DEPENDENCY: LW -> BEQ");
            else
                $display("DEPENDENCY: ADD -> BEQ");

            $display("Distance          : %0d", distance);

            if (expect_taken)
                $display("Branch outcome    : TAKEN");
            else
                $display("Branch outcome    : NOT TAKEN");

            $display("Branch PC         : %08h", captured_branch_pc);
            $display("Branch instruction: %08h", branch_instruction);

            $display("ForwardA_D        : %b", captured_forwardA);
            $display("ForwardB_D        : %b", captured_forwardB);

            $display("Src1D             : %08h", captured_src1);
            $display("Src2D             : %08h", captured_src2);

            $display("EqualD            : %b", captured_equal);
            $display("Dependency stalls : %0d", stall_cycles);

            $display("BranchTakenD      : %b", captured_taken);
            $display("Redirect accepted : %b", captured_redirect);
            $display("FlushD            : %b", captured_flushD);
            $display("FlushE            : %b", captured_flushE);
            $display("Next PC (PCNextF) : %08h", captured_next_pc);

            // -------------------------------------------------
            // O. APPLY BRANCH DECISION EDGE
            // -------------------------------------------------
            @(posedge clk);
            #1;
            if (PCF !== captured_next_pc)
                $fatal(1, "FAIL: PC update does not match captured PCNextF");

            // Check the actual next valid ID instruction and the branch
            // retirement metadata. Sample post-edge, after NBA updates.
            timeout_count = 0;
            begin : check_completion
                logic retired_seen;
                logic next_seen;
                retired_seen = 1'b0;
                next_seen = 1'b0;
                while (!(retired_seen && next_seen) && timeout_count < 30) begin
                    if (!retired_seen &&
                        PCPlus4W_mon === (captured_branch_pc + 32'd4)) begin
                        if (StallCyclesW_mon !== expected_stall[1:0])
                            $fatal(1, "FAIL: Retirement-aligned stall metadata mismatch");
                        retired_seen = 1'b1;
                    end
                    if (!next_seen && dp.PCPlus4D != 32'd0) begin
                        if (expect_taken) begin
                            if (dp.PCD !== captured_target_pc || InstrD !== target_instruction)
                                $fatal(1, "FAIL: Wrong first valid ID instruction after taken branch");
                        end else begin
                            if (dp.PCD !== (captured_branch_pc + 32'd4) || InstrD !== fallthrough_instruction)
                                $fatal(1, "FAIL: Wrong first valid ID instruction after not-taken branch");
                        end
                        next_seen = 1'b1;
                    end
                    if (!(retired_seen && next_seen)) begin
                        @(posedge clk);
                        #1;
                    end
                    timeout_count = timeout_count + 1;
                end
                if (!retired_seen || !next_seen)
                    $fatal(1, "FAIL: Branch retirement or control-flow timeout");
            end
            $display("Retirement stall metadata: PASS");

            total_pass = total_pass + 1;

            $display("Control-flow check : PASS");
            $display("RESULT              : PASS");
            $display("========================================");

        end

    endtask

    // =====================================================
    // 10. MAIN TEST SEQUENCE: 24 CASES
    // =====================================================
    initial begin
        cpu_reset = 1'b1;
        dmem_reset = 1'b1;
        loader_we = 1'b0;
        loader_addr = 13'd0;
        loader_data = 32'd0;
        total_pass = 0;
        $display("CPU C2 FPGA - RS1/RS2 DATA DEPENDENCY SUITE");

        for (int r = 0; r < 2; r = r + 1) begin
            for (int l = 0; l < 2; l = l + 1) begin
                for (int d = 0; d < 3; d = d + 1) begin
                    run_case(r != 0, l != 0, d, 1'b0);
                    run_case(r != 0, l != 0, d, 1'b1);
                end
            end
            $display("RS%0d: 12/12 PASS", r + 1);
        end
        if (total_pass != 24)
            $fatal(1, "CPU C2 TEST SUITE INCOMPLETE");
        $display("ALL CPU C2 DEPENDENCY TESTS PASSED");
        $display("TOTAL: %0d / 24", total_pass);
        $finish;
    end

    // =====================================================
    // 11. GLOBAL SIMULATION TIMEOUT
    // =====================================================

    initial begin
        #100000;
        $fatal(1, "GLOBAL SIMULATION TIMEOUT");
    end

endmodule
