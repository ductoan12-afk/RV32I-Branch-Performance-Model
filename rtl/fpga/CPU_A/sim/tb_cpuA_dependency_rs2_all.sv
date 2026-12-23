`timescale 1ns / 1ps

module tb_cpuA_dependency_rs2_all;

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
    // =====================================================

    logic [31:0] IMEM [0:IMEM_WORDS-1];
    logic [31:0] InstrF;
    logic [31:0] PCF;
    logic [31:0] PCNextF;
    logic StallF;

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
            imm[12], imm[10:5], rs2, rs1,
            3'b000, imm[4:1], imm[11], 7'b1100011
        };
    endfunction

    // =====================================================
    // 4. FPGA DATA MEMORY
    // =====================================================

    logic loader_we;
    logic [12:0] loader_addr;
    logic [31:0] loader_data;

    logic [31:0] ALUresultM;
    logic [31:0] WriteDataM;
    logic mem_writeM;
    logic [31:0] ReadDataM;

    logic [31:0] ALUResultE;
    logic [2:0] funct3E;
    logic [2:0] funct3M;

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
    // 5. CPU A CONTROLLER SIGNALS
    // =====================================================

    logic regwriteD;
    logic [2:0] ImmSrcD;
    logic alu_srcD;
    logic memwriteD;
    logic [1:0] result_srcD;
    logic branchD;
    logic jumpD;
    logic [3:0] ALUcontrolD;

    logic ZeroE;
    logic LessE;
    logic branchE;
    logic jumpE;
    logic PCSrcE;

    logic [31:0] InstrD;
    logic [31:0] PCPlus4W_mon;

    // =====================================================
    // 6. CPU A FPGA DATAPATH
    // =====================================================

    riscv_pipelined dp (
        .clk          (clk),
        .reset        (cpu_reset),
        .PCSrc        (PCSrcE),
        .PCF          (PCF),
        .PCNextF      (PCNextF),
        .InstrF       (InstrF),
        .StallF       (StallF),
        .ALUresultM   (ALUresultM),
        .WriteDataM   (WriteDataM),
        .mem_writeM   (mem_writeM),
        .ReadDataM    (ReadDataM),
        .regwriteD    (regwriteD),
        .result_srcD  (result_srcD),
        .memwriteD    (memwriteD),
        .jumpD        (jumpD),
        .branchD      (branchD),
        .ALUcontrolD  (ALUcontrolD),
        .alu_srcD     (alu_srcD),
        .ImmSrcD      (ImmSrcD),
        .InstrD       (InstrD),
        .ZeroE        (ZeroE),
        .LessE        (LessE),
        .ALUResultE   (ALUResultE),
        .branchE      (branchE),
        .jumpE        (jumpE),
        .funct3E      (funct3E),
        .funct3M      (funct3M),
        .PCPlus4W_mon (PCPlus4W_mon)
    );

    // =====================================================
    // 7. CPU A CONTROLLER
    // CONDITIONAL BRANCH RESOLUTION AT EX
    // =====================================================

    Controller ctrl (
        .opcode      (InstrD[6:0]),
        .funct3D     (InstrD[14:12]),
        .funct7      (InstrD[30]),
        .branchE     (branchE),
        .jumpE       (jumpE),
        .funct3E     (funct3E),
        .ZeroE       (ZeroE),
        .LessE       (LessE),
        .regwriteD   (regwriteD),
        .ImmSrcD     (ImmSrcD),
        .alu_srcD    (alu_srcD),
        .memwriteD   (memwriteD),
        .result_srcD (result_srcD),
        .branchD     (branchD),
        .jumpD       (jumpD),
        .ALUcontrolD (ALUcontrolD),
        .PCSrcE      (PCSrcE)
    );

    integer total_pass;

    // =====================================================
    // 8. RS2 DEPENDENCY TEST TASK
    //
    // Producer writes x5.
    // BEQ consumes x5 as RS2:
    //     beq x0, x5, target
    // =====================================================

    task automatic run_case(
        input logic is_load,
        input integer distance,
        input logic expect_taken
    );

        integer j;
        integer branch_idx;
        integer timeout_count;
        integer stall_cycles;
        integer expected_stalls;

        logic resolved;
        logic target_seen;
        logic fallthrough_seen;

        logic [31:0] expected_value;
        logic [31:0] branch_instruction;
        logic [31:0] fallthrough_instruction;
        logic [31:0] target_instruction;
        logic [31:0] expected_branch_pc;

        logic [1:0] expected_forwardB;
        logic [1:0] captured_forwardA;
        logic [1:0] captured_forwardB;

        logic [31:0] captured_srcA;
        logic [31:0] captured_srcB;

        logic captured_equal;
        logic captured_redirect;
        logic captured_flushD;
        logic captured_flushE;

        logic [31:0] captured_branch_pc;
        logic [31:0] captured_target_pc;
        logic [31:0] captured_next_pc;

        begin

            if ((distance < 0) || (distance > 2))
                $fatal(1, "Invalid dependency distance");

            // A. RESET CPU
            @(negedge clk);

            cpu_reset  = 1'b1;
            dmem_reset = 1'b1;
            loader_we  = 1'b0;

            // B. CLEAR INSTRUCTION MEMORY
            for (j = 0; j < IMEM_WORDS; j = j + 1)
                IMEM[j] = NOP;

            expected_value =
                expect_taken ? 32'd0 : 32'd1;

            // C. PRODUCER AT PC = 0x10
            if (is_load) begin

                // lw x5, 0(x0)
                IMEM[4] = enc_lw(
                    5'd5, 5'd0, 12'd0
                );

            end
            else begin

                // addi x1, x0, 0/1
                IMEM[0] = enc_addi(
                    5'd1, 5'd0,
                    expect_taken ? 12'd0 : 12'd1
                );

                // add x5, x1, x0
                IMEM[4] = enc_add(
                    5'd5, 5'd1, 5'd0
                );

            end

            // D. BRANCH POSITION
            branch_idx = 5 + distance;
            expected_branch_pc = branch_idx * 4;

            // beq x0, x5, +12
            // Machine code: 00500663
            branch_instruction = enc_beq(
                5'd0, 5'd5, 13'd12
            );

            fallthrough_instruction = enc_addi(
                5'd6, 5'd0, 12'd6
            );

            target_instruction = enc_addi(
                5'd7, 5'd0, 12'd7
            );

            IMEM[branch_idx]     = branch_instruction;
            IMEM[branch_idx + 1] = fallthrough_instruction;

            IMEM[branch_idx + 2] = enc_addi(
                5'd8, 5'd0, 12'd8
            );

            IMEM[branch_idx + 3] = target_instruction;

            // E. WAIT WITH CPU RESET ASSERTED
            repeat (3) @(posedge clk);

            // F. LOAD DATA RAM WORD 0
            @(negedge clk);

            dmem_reset  = 1'b0;
            loader_addr = 13'd0;
            loader_data = expected_value;
            loader_we   = 1'b1;

            @(posedge clk);
            #1;

            @(negedge clk);

            loader_we = 1'b0;
            cpu_reset = 1'b0;

            // G. EXPECTED FORWARDING TO RS2
            // 00 = Register File
            // 01 = WB
            // 10 = MEM

            if (!is_load) begin

                case (distance)
                    0: expected_forwardB = 2'b10;
                    1: expected_forwardB = 2'b01;
                    2: expected_forwardB = 2'b00;
                    default: expected_forwardB = 2'bxx;
                endcase

            end
            else begin

                case (distance)
                    0: expected_forwardB = 2'b01;
                    1: expected_forwardB = 2'b01;
                    2: expected_forwardB = 2'b00;
                    default: expected_forwardB = 2'bxx;
                endcase

            end

            expected_stalls =
                (is_load && distance == 0) ? 1 : 0;

            stall_cycles = 0;
            timeout_count = 0;
            resolved = 1'b0;

            captured_forwardA = 2'bxx;
            captured_forwardB = 2'bxx;

            captured_srcA = 32'hxxxxxxxx;
            captured_srcB = 32'hxxxxxxxx;

            captured_equal = 1'bx;
            captured_redirect = 1'bx;
            captured_flushD = 1'bx;
            captured_flushE = 1'bx;

            captured_branch_pc = 32'hxxxxxxxx;
            captured_target_pc = 32'hxxxxxxxx;
            captured_next_pc = 32'hxxxxxxxx;

            // H. WAIT FOR BRANCH RESOLUTION AT EX
            while (!resolved && timeout_count < 150) begin

                @(negedge clk);
                #1;

                // Count stalls only while this BEQ is held in ID.
                if ((InstrD === branch_instruction) &&
                    (dp.PCD === expected_branch_pc) &&
                    (dp.StallD === 1'b1)) begin

                    stall_cycles = stall_cycles + 1;

                end

                // CPU A resolves conditional branch at EX.
                if ((dp.branchE === 1'b1) &&
                    (dp.PCE === expected_branch_pc)) begin

                    resolved = 1'b1;

                    captured_forwardA = dp.ForwardA;
                    captured_forwardB = dp.ForwardB;

                    captured_srcA = dp.SrcA;
                    captured_srcB = dp.SrcB;

                    captured_equal = ZeroE;
                    captured_redirect = PCSrcE;

                    captured_flushD = dp.FlushD;
                    captured_flushE = dp.FlushE;

                    captured_branch_pc = dp.PCE;
                    captured_target_pc = dp.PCTargetE;
                    captured_next_pc = PCNextF;

                end

                timeout_count = timeout_count + 1;

            end

            // I. CHECK BRANCH RESOLUTION
            if (!resolved)
                $fatal(1, "FAIL: EX branch resolution timeout");

            if (captured_branch_pc !== expected_branch_pc)
                $fatal(1, "FAIL: Branch PC mismatch");

            if (captured_target_pc !==
                (expected_branch_pc + 32'd12))
                $fatal(1, "FAIL: Branch target mismatch");

            // J. CHECK FORWARDING AND ACTUAL ALU OPERANDS
            if (captured_forwardA !== 2'b00)
                $fatal(1, "FAIL: Unexpected ForwardA for x0");

            if (captured_forwardB !== expected_forwardB)
                $fatal(1, "FAIL: Incorrect ForwardB for RS2");

            if (captured_srcA !== 32'd0)
                $fatal(1, "FAIL: Incorrect ALU operand A (RS1)");

            if (captured_srcB !== expected_value)
                $fatal(1, "FAIL: Incorrect ALU operand B (RS2)");

            // K. CHECK BEQ RESULT
            if (captured_equal !== expect_taken)
                $fatal(1, "FAIL: ZeroE mismatch");

            if (captured_redirect !== expect_taken)
                $fatal(1, "FAIL: PCSrcE mismatch");

            // L. CHECK DEPENDENCY STALL
            if (stall_cycles != expected_stalls)
                $fatal(1, "FAIL: Dependency stall count mismatch");

            // M. CHECK FLUSH
            if (captured_flushD !== expect_taken)
                $fatal(1, "FAIL: FlushD mismatch");

            if (captured_flushE !== expect_taken)
                $fatal(1, "FAIL: FlushE mismatch");

            if (jumpE !== 1'b0)
                $fatal(1, "FAIL: Unexpected JAL/JALR");

            // N. DISPLAY RESULT
            $display("");
            $display("========================================");
            $display("CPU A - RS2 DEPENDENCY TEST");

            if (is_load)
                $display("DEPENDENCY: LW -> BEQ (RS2)");
            else
                $display("DEPENDENCY: ADD -> BEQ (RS2)");

            $display("Distance          : %0d", distance);

            if (expect_taken)
                $display("Branch outcome    : TAKEN");
            else
                $display("Branch outcome    : NOT TAKEN");

            $display("Branch PC         : %08h", captured_branch_pc);
            $display("Branch instruction: %08h", branch_instruction);

            $display("ForwardA          : %b", captured_forwardA);
            $display("ForwardB          : %b", captured_forwardB);

            $display("ALU SrcA (RS1)    : %08h", captured_srcA);
            $display("ALU SrcB (RS2)    : %08h", captured_srcB);

            $display("ZeroE             : %b", captured_equal);
            $display("Dependency stalls : %0d", stall_cycles);

            $display("PCSrcE            : %b", captured_redirect);
            $display("FlushD            : %b", captured_flushD);
            $display("FlushE            : %b", captured_flushE);

            $display("Branch target     : %08h", captured_target_pc);
            $display("Next PC (PCNextF) : %08h", captured_next_pc);

            // O. APPLY BRANCH DECISION
            @(posedge clk);
            #1;

            // P. VERIFY CONTROL FLOW
            timeout_count = 0;
            target_seen = 1'b0;
            fallthrough_seen = 1'b0;

            if (expect_taken) begin

                if (PCF !== captured_target_pc)
                    $fatal(1, "FAIL: PC did not redirect to target");

                while (!target_seen && timeout_count < 30) begin

                    @(negedge clk);
                    #1;

                    if ((dp.PCD === captured_target_pc) &&
                        (InstrD === target_instruction))
                        target_seen = 1'b1;

                    timeout_count = timeout_count + 1;

                end

                if (!target_seen)
                    $fatal(1, "FAIL: Taken branch did not reach target");

            end
            else begin

                if (dp.PCE === (captured_branch_pc + 32'd4))
                    fallthrough_seen = 1'b1;

                if (!fallthrough_seen)
                    $fatal(1, "FAIL: Not-taken branch did not advance to fall-through");

            end

            total_pass = total_pass + 1;

            $display("Control-flow check : PASS");
            $display("RESULT              : PASS");
            $display("========================================");

        end

    endtask

    // =====================================================
    // 9. MAIN TEST SEQUENCE: 12 CASES
    // =====================================================

    initial begin

        cpu_reset = 1'b1;
        dmem_reset = 1'b1;

        loader_we = 1'b0;
        loader_addr = 13'd0;
        loader_data = 32'd0;

        total_pass = 0;

        $display("");
        $display("****************************************");
        $display(" CPU A FPGA - RS2 DATA DEPENDENCY SUITE");
        $display(" BRANCH RESOLUTION AT EX");
        $display(" BEQ OPERAND: RS2 (x5)");
        $display("****************************************");

        // ADD -> BEQ, RS2
        run_case(1'b0, 0, 1'b0);
        run_case(1'b0, 0, 1'b1);

        run_case(1'b0, 1, 1'b0);
        run_case(1'b0, 1, 1'b1);

        run_case(1'b0, 2, 1'b0);
        run_case(1'b0, 2, 1'b1);

        // LW -> BEQ, RS2
        run_case(1'b1, 0, 1'b0);
        run_case(1'b1, 0, 1'b1);

        run_case(1'b1, 1, 1'b0);
        run_case(1'b1, 1, 1'b1);

        run_case(1'b1, 2, 1'b0);
        run_case(1'b1, 2, 1'b1);

        // FINAL SUMMARY
        $display("");
        $display("****************************************");

        if (total_pass == 12) begin
            $display("ALL CPU A RS2 TESTS PASSED");
            $display("TOTAL: %0d / 12", total_pass);
        end
        else begin
            $fatal(1, "CPU A RS2 TEST SUITE INCOMPLETE");
        end

        $display("****************************************");
        $finish;

    end

    // =====================================================
    // 10. GLOBAL SIMULATION TIMEOUT
    // =====================================================

    initial begin
        #50000;
        $fatal(1, "GLOBAL SIMULATION TIMEOUT");
    end

endmodule