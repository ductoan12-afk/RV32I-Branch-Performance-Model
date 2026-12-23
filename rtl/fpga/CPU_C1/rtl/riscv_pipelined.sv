`timescale 1ns / 1ps

// ============================================================
// RV32I PIPELINED DATAPATH - FPGA CPU C
// Derived from the working FPGA CPU A datapath.
// Preserves synchronous instruction-BRAM fetch and FENCE.I.
// Conditional branches resolve in ID; JAL/JALR redirect in EX.
// ============================================================
module riscv_pipelined (
    input  logic        clk,
    input  logic        reset,

    // Existing top-level connection: Controller.PCSrcE.
    // In CPU C, this is the EX-stage JAL/JALR redirect.
    input  logic        PCSrc,

    // ID-stage conditional branch redirect request.
    input  logic        PCSrcD,

    // Instruction Memory
    output logic [31:0] PCF,
    output logic [31:0] PCNextF,
    input  logic [31:0] InstrF,

    // Stall output for synchronous instruction BRAM
    output logic        StallF,

    // Data Memory
    output logic [31:0] ALUresultM,
    output logic [31:0] WriteDataM,
    output logic        mem_writeM,
    input  logic [31:0] ReadDataM,

    // Control Unit: decode-stage controls
    input  logic        regwriteD,
    input  logic [1:0]  result_srcD,
    input  logic        memwriteD,
    input  logic        jumpD,
    input  logic        branchD,
    input  logic [3:0]  ALUcontrolD,
    input  logic        alu_srcD,
    input  logic [2:0]  ImmSrcD,

    // Datapath outputs used by Controller/debug
    output logic [31:0] InstrD,
    output logic        ZeroE,
    output logic        LessE,
    output logic [31:0] ALUResultE,
    output logic        branchE,
    output logic        jumpE,
    output logic [2:0]  funct3E,
    output logic [2:0]  funct3M,

    // Branch comparison outputs for CPU C Controller
    output logic        EqualD,
    output logic        LessSignedD,
    output logic        LessUnsignedD,

    // Performance monitoring only; does not control CPU behavior.
    output logic [31:0] PCPlus4W_mon,
    output logic        BranchResolvedD_mon,
    output logic        BranchTakenD_mon,
    output logic [1:0]  StallCyclesW_mon
);

    logic fence_iD;
    logic fence_iE;
    logic fence_i_wait;
    logic fence_i_start;
    logic HazardStallF;

    // ========================================================
    // INTERNAL SIGNALS
    // ========================================================

    // IF stage
    logic [31:0] PCPlus4F;
    logic [31:0] PC_BRAM;
    logic [31:0] PCPlus4_BRAM;
    logic [31:0] PCNextBranch;
    logic [31:0] PCTargetD;
    logic [31:0] PCTargetE;
    logic        FetchValidF;
    logic        FetchFlushPendingF;
    logic        PCSrcD_Valid;

    // ID stage
    logic [31:0] rd1D, rd2D;
    logic [31:0] PCD;
    logic [4:0]  Rs1D, Rs2D, RdD;
    logic [31:0] ImmExtD;
    logic [31:0] PCPlus4D;
    logic [31:0] Src1D, Src2D;

    // EX stage
    logic        regwriteE;
    logic [1:0]  result_srcE;
    logic        memwriteE;
    logic [3:0]  ALUcontrolE;
    logic        alu_srcE;
    logic [2:0]  ImmSrcE;
    logic [31:0] rd1E, rd2E, PCE;
    logic [31:0] ImmExtE, PCPlus4E;
    logic [31:0] WriteDataE, SrcA, SrcB;
    logic [31:0] SrcAForwarded;
    logic [4:0]  Rs1E, Rs2E, RdE;

    // MEM stage
    logic        regwriteM;
    logic [1:0]  result_srcM;
    logic [4:0]  RdM;
    logic [31:0] PCPlus4M;
    logic [31:0] ResultM;

    // WB stage
    logic        regwriteW;
    logic [31:0] ALUresultW, ReadDataW, PCPlus4W;
    logic [1:0]  result_srcW;
    logic [31:0] ResultW;
    logic [4:0]  RdW;

    assign PCPlus4W_mon = PCPlus4W;

    // Hazard Unit
    logic        StallD;
    logic        FlushD;
    logic        FlushE;
    logic [1:0]  ForwardA, ForwardB;
    logic [1:0]  ForwardA_D, ForwardB_D;

    // ========================================================
    // RETIREMENT-ALIGNED DATA-HAZARD STALL METADATA (MONITOR ONLY)
    // Two bits per instruction: 0..3 cycles, sufficient for the
    // current fixed-latency pipeline and proposed forwarding variants
    // (at most two consecutive data-stall cycles). No control feedback.
    // ========================================================
    logic [1:0] stall_d_mon, stall_e_mon, stall_m_mon, stall_w_mon;
    logic stall_hold_d_mon, id_ex_accept_mon;

    // Count only when a valid ID instruction is actually held.
    // Match IF/ID CLR priority; exclude redirects and fence recovery.
    assign stall_hold_d_mon = (PCPlus4D != 32'd0) && StallD &&
                              !FlushD && !FetchFlushPendingF &&
                              FetchValidF && !fence_i_start && !fence_i_wait;

    // Match the actual ID/EX clear condition in this datapath.
    // A valid taken ID branch clears IF/ID, not its own ID/EX entry.
    // Do not use FlushD or PCSrcD_Valid to reject ID/EX acceptance.
    assign id_ex_accept_mon = (PCPlus4D != 32'd0) &&
                              !FlushE && !fence_i_start && !fence_i_wait;

    always_ff @(posedge clk or posedge reset) begin
        if (reset) begin
            stall_d_mon <= 2'd0;
            stall_e_mon <= 2'd0;
            stall_m_mon <= 2'd0;
            stall_w_mon <= 2'd0;
        end else begin
            if (stall_hold_d_mon)
                stall_d_mon <= stall_d_mon + 2'd1;
            else
                stall_d_mon <= 2'd0;

            if (id_ex_accept_mon)
                stall_e_mon <= stall_d_mon;
            else
                stall_e_mon <= 2'd0;

            stall_m_mon <= stall_e_mon;
            stall_w_mon <= stall_m_mon;
        end
    end

    assign StallCyclesW_mon = stall_w_mon;

`ifndef SYNTHESIS
    // Catch a future change that invalidates the metadata width bound.
    always @(posedge clk) begin
        if (!reset && stall_hold_d_mon && (stall_d_mon == 2'd3))
            $fatal(1, "Stall metadata overflow: increase width and review hazard policy");
    end
`endif

    // FENCE.I detection: opcode 0001111, funct3 001.
    // This sideband flag follows the instruction from ID to EX.
    assign fence_iD =
        (InstrD[6:0]   == 7'b0001111) &&
        (InstrD[14:12] == 3'b001);

    // Generate one fence-start cycle, followed by one full
    // fetch-stall cycle so the preceding MEM-stage store can
    // complete its synchronous write to Instruction BRAM.
    assign fence_i_start = fence_iE && !fence_i_wait;

    // Accept an ID branch only if it is valid, not stalled,
    // not cancelled by an older EX redirect, and not in FENCE.I.
    assign PCSrcD_Valid =
        PCSrcD &&
        (PCPlus4D != 32'd0) &&
        !StallD &&
        !PCSrc &&
        !fence_i_start &&
        !fence_i_wait;

    // Monitoring: count a valid conditional branch resolved at ID.
    assign BranchResolvedD_mon =
        branchD &&
        (PCPlus4D != 32'd0) &&
        !StallD &&
        !PCSrc &&
        !fence_i_start &&
        !fence_i_wait;

    assign BranchTakenD_mon = PCSrcD_Valid;

    // Keep the original hazard stall and add the FENCE.I stall.
    // Hazard_Unit drives HazardStallF; StallF includes fence stalls.
    assign StallF = HazardStallF || fence_i_start || fence_i_wait;

    always_ff @(posedge clk or posedge reset) begin
        if (reset) begin
            fence_iE     <= 1'b0;
            fence_i_wait <= 1'b0;
        end
        else begin
            fence_i_wait <= fence_i_start;

            // Match the ID/EX pipeline-register advance.
            // A valid ID branch must not flush its own instruction.
            if (fence_i_start || FlushE || PCSrc)
                fence_iE <= 1'b0;
            else
                fence_iE <= fence_iD;
        end
    end

    // ========================================================
    // STAGE 1: IF
    // ========================================================

    // Select sequential PC or the ID-resolved branch target.
    mux2 #(
        .WIDTH(32)
    ) pc_branch_mux (
        .d0  (PCPlus4F),
        .d1  (PCTargetD),
        .sel (PCSrcD_Valid),
        .y   (PCNextBranch)
    );

    // EX jump redirect (JAL/JALR) has priority over ID branch.
    mux2 #(
        .WIDTH(32)
    ) pc_next_mux (
        .d0  (PCNextBranch),
        .d1  (PCTargetE),
        .sel (PCSrc),
        .y   (PCNextF)
    );

    // PC register
    always_ff @(posedge clk) begin
        if (reset)
            PCF <= 32'd0;
        else if (fence_i_start)
            // Restart fetch immediately after FENCE.I.
            PCF <= PCPlus4E;
        else if (!StallF)
            PCF <= PCNextF;
    end

    // --------------------------------------------------------
    // Synchronous BRAM fetch alignment
    // --------------------------------------------------------
    always_ff @(posedge clk or posedge reset) begin
        if (reset) begin
            PC_BRAM            <= 32'd0;
            PCPlus4_BRAM       <= 32'd0;
            FetchValidF        <= 1'b0;
            FetchFlushPendingF <= 1'b0;
        end
        else begin
            // Keep BRAM address metadata aligned with InstrF.
            if (!StallF) begin
                PC_BRAM      <= PCF;
                PCPlus4_BRAM <= PCPlus4F;
            end

            // Either redirect invalidates the prefetched instruction.
            if (PCSrc || PCSrcD_Valid) begin
                FetchValidF        <= 1'b0;
                FetchFlushPendingF <= 1'b1;
            end
            // FENCE.I discards any already-prefetched instruction.
            else if (fence_i_start || fence_i_wait) begin
                FetchValidF        <= 1'b0;
                FetchFlushPendingF <= 1'b1;
            end
            // During a data-hazard or fence stall, hold fetch state.
            else if (!StallF) begin
                if (FetchFlushPendingF) begin
                    FetchValidF        <= 1'b1;
                    FetchFlushPendingF <= 1'b0;
                end
                else begin
                    FetchValidF <= 1'b1;
                end
            end
        end
    end

    // PC + 4
    adder #(
        .WIDTH(32)
    ) adderF (
        .d0 (PCF),
        .d1 (32'd4),
        .y  (PCPlus4F)
    );

    // ID branch target = instruction PC + sign-extended branch offset.
    assign PCTargetD = PCD + ImmExtD;

    // ========================================================
    // PIPELINE REGISTER: IF/ID
    // ========================================================
    // This instance uses the reg_id_id module listed in the
    // copied Vivado project's Sources hierarchy.
    reg_if_id reg_id_if_pipeline (
        .clk      (clk),
        .reset    (reset),
        .EN       (!StallD && FetchValidF),
        .CLR      (FlushD || FetchFlushPendingF || !FetchValidF ||
                   fence_i_start || fence_i_wait),
        .InstrF   (InstrF),
        .PCF      (PC_BRAM),
        .PCPlus4F (PCPlus4_BRAM),
        .InstrD   (InstrD),
        .PCD      (PCD),
        .PCPlus4D (PCPlus4D)
    );

    // ========================================================
    // STAGE 2: ID
    // ========================================================
    assign Rs1D = InstrD[19:15];
    assign Rs2D = InstrD[24:20];
    assign RdD  = InstrD[11:7];
    logic UsesRs1D, UsesRs2D;
    logic [4:0] Rs1D_Hazard, Rs2D_Hazard;    
// ========================================================
// SOURCE OPERAND USAGE DECODE
// Prevent false-positive load-use hazards
// ========================================================

    always_comb begin
        UsesRs1D = 1'b0;
        UsesRs2D = 1'b0;
    
        case (InstrD[6:0])
    
            // Instructions using both RS1 and RS2
            7'b0110011,  // R-type
            7'b0100011,  // STORE
            7'b1100011:  // BRANCH
            begin
                UsesRs1D = 1'b1;
                UsesRs2D = 1'b1;
            end
    
            // Instructions using RS1 only
            7'b0010011,  // I-type ALU
            7'b0000011,  // LOAD
            7'b1100111:  // JALR
            begin
                UsesRs1D = 1'b1;
                UsesRs2D = 1'b0;
            end
    
            // Instructions without register source operands
            7'b0110111,  // LUI
            7'b0010111,  // AUIPC
            7'b1101111,  // JAL
            7'b0001111:  // FENCE / FENCE.I
            begin
                UsesRs1D = 1'b0;
                UsesRs2D = 1'b0;
            end
    
            default: begin
                UsesRs1D = 1'b0;
                UsesRs2D = 1'b0;
            end
    
        endcase
    end
    
    assign Rs1D_Hazard = UsesRs1D ? Rs1D : 5'd0;
    assign Rs2D_Hazard = UsesRs2D ? Rs2D : 5'd0;
    Register_file Register_fileD (
        .clk  (clk),
        .we3  (regwriteW),
        .a1   (Rs1D),
        .a2   (Rs2D),
        .a3   (RdW),
        .wd3  (ResultW),
        .rd1  (rd1D),
        .rd2  (rd2D)
    );

    extend extendD (
        .Instr  (InstrD[31:7]),
        .ImmSrc (ImmSrcD),
        .ImmExt (ImmExtD)
    );

    // Result available from MEM for ID-stage branch forwarding.
    mux3 #(
        .WIDTH(32)
    ) ResultM_ForwardMux (
        .d0  (ALUresultM),
        .d1  (ReadDataM),
        .d2  (PCPlus4M),
        .sel (result_srcM),
        .y   (ResultM)
    );

    // Four-way forwarding for branch operand 1 at ID.
    // 00=Register File, 01=WB, 10=MEM, 11=EX.
    // ========================================================
// CPU C1: ID-stage branch forwarding
// EX-to-ID forwarding is disabled.
// 00 = Register File, 01 = WB, 10 = MEM.
// ========================================================

    mux3 #(
        .WIDTH(32)
    ) forwardA_D_mux (
        .d0  (rd1D),
        .d1  (ResultW),
        .d2  (ResultM),
        .sel (ForwardA_D),
        .y   (Src1D)
    );
    
    mux3 #(
        .WIDTH(32)
    ) forwardB_D_mux (
        .d0  (rd2D),
        .d1  (ResultW),
        .d2  (ResultM),
        .sel (ForwardB_D),
        .y   (Src2D)
    );

    // CPU C resolves conditional branches in ID.
    Branch_Comparator Branch_ComparatorD (
        .Src1D         (Src1D),
        .Src2D         (Src2D),
        .EqualD        (EqualD),
        .LessSignedD   (LessSignedD),
        .LessUnsignedD (LessUnsignedD)
    );

    // ========================================================
    // PIPELINE REGISTER: ID/EX
    // ========================================================
    reg_id_ex reg_id_ex_pipeline (
        .clk         (clk),
        .reset       (reset),
        .CLR         (FlushE || fence_i_start || fence_i_wait),

        .regwriteD   (regwriteD),
        .result_srcD (result_srcD),
        .mem_writeD  (memwriteD),
        .jumpD       (jumpD),
        .branchD     (branchD),
        .ALUcontrolD (ALUcontrolD),
        .alu_srcD    (alu_srcD),
        .ImmSrcD     (ImmSrcD),

        .rd1D        (rd1D),
        .rd2D        (rd2D),
        .PCD         (PCD),
        .Rs1D        (Rs1D),
        .Rs2D        (Rs2D),
        .RdD         (RdD),
        .ImmExtD     (ImmExtD),
        .PCPlus4D    (PCPlus4D),
        .funct3D     (InstrD[14:12]),

        .regwriteE   (regwriteE),
        .result_srcE (result_srcE),
        .mem_writeE  (memwriteE),
        .jumpE       (jumpE),
        .branchE     (branchE),
        .ALUcontrolE (ALUcontrolE),
        .alu_srcE    (alu_srcE),
        .ImmSrcE     (ImmSrcE),

        .rd1E        (rd1E),
        .rd2E        (rd2E),
        .PCE         (PCE),
        .Rs1E        (Rs1E),
        .Rs2E        (Rs2E),
        .RdE         (RdE),
        .ImmExtE     (ImmExtE),
        .PCPlus4E    (PCPlus4E),
        .funct3E     (funct3E)
    );

    // ========================================================
    // STAGE 3: EX
    // ========================================================

    // Existing EX forwarding for ALU input A.
    mux3 #(
        .WIDTH(32)
    ) forwardA_mux (
        .d0  (rd1E),
        .d1  (ResultW),
        .d2  (ALUresultM),
        .sel (ForwardA),
        .y   (SrcAForwarded)
    );

    assign SrcA =
        (ImmSrcE == 3'b100) ? 32'd0 :
        (ImmSrcE == 3'b101) ? PCE :
                              SrcAForwarded;

    // Existing EX forwarding for ALU input B / store data.
    mux3 #(
        .WIDTH(32)
    ) forwardB_mux (
        .d0  (rd2E),
        .d1  (ResultW),
        .d2  (ALUresultM),
        .sel (ForwardB),
        .y   (WriteDataE)
    );

    mux2 #(
        .WIDTH(32)
    ) MUX2_ALUsrcE (
        .d0  (WriteDataE),
        .d1  (ImmExtE),
        .sel (alu_srcE),
        .y   (SrcB)
    );

    // ALU remains unchanged: shared 33-bit-adder ALU of CPU A/C.
    alu ALU_UNIT (
        .SrcA       (SrcA),
        .SrcB       (SrcB),
        .ALUcontrol (ALUcontrolE),
        .ALUresult  (ALUResultE),
        .Zero       (ZeroE),
        .Less       (LessE)
    );

    // EX redirect now handles jumps only.
    // Conditional branch target is generated in ID.
    always_comb begin
        if (jumpE && (ImmSrcE == 3'b000))
            PCTargetE = ALUResultE & 32'hFFFFFFFE; // JALR
        else
            PCTargetE = PCE + ImmExtE;              // JAL
    end

    // ========================================================
    // PIPELINE REGISTER: EX/MEM
    // ========================================================
    reg_ex_mem reg_ex_mem_pipeline (
        .clk         (clk),
        .reset       (reset),
        .regwriteE   (regwriteE),
        .result_srcE (result_srcE),
        .mem_writeE  (memwriteE),
        .ALUresultE  (ALUResultE),
        .WriteDataE  (WriteDataE),
        .PCPlus4E    (PCPlus4E),
        .RdE         (RdE),
        .funct3E     (funct3E),
        .regwriteM   (regwriteM),
        .result_srcM (result_srcM),
        .mem_writeM  (mem_writeM),
        .ALUresultM  (ALUresultM),
        .WriteDataM  (WriteDataM),
        .PCPlus4M    (PCPlus4M),
        .RdM         (RdM),
        .funct3M     (funct3M)
    );

    // ========================================================
    // PIPELINE REGISTER: MEM/WB
    // ========================================================
    reg_mem_wb reg_mem_wb_pipeline (
        .clk         (clk),
        .reset       (reset),
        .regwriteM   (regwriteM),
        .result_srcM (result_srcM),
        .RAM_RD      (ReadDataM),
        .ALUresultM  (ALUresultM),
        .RdM         (RdM),
        .PCPlus4M    (PCPlus4M),
        .regwriteW   (regwriteW),
        .result_srcW (result_srcW),
        .ALUresultW  (ALUresultW),
        .ReadDataW   (ReadDataW),
        .RdW         (RdW),
        .PCPlus4W    (PCPlus4W)
    );

    // ========================================================
    // STAGE 5: WB
    // ========================================================
    mux3 #(
        .WIDTH(32)
    ) MUX3_ResultW (
        .d0  (ALUresultW),
        .d1  (ReadDataW),
        .d2  (PCPlus4W),
        .sel (result_srcW),
        .y   (ResultW)
    );

    // ========================================================
    // HAZARD UNIT
    // ========================================================
    Hazard_Unit Hazard_Unit_datapath (
        .Rs1D       (Rs1D_Hazard),
        .Rs2D       (Rs2D_Hazard),
        .Rs1E       (Rs1E),
        .Rs2E       (Rs2E),
        .RdE        (RdE),
        .RdM        (RdM),
        .RdW        (RdW),
        .regwriteM  (regwriteM),
        .regwriteW  (regwriteW),
        .regwriteE  (regwriteE),
        .result_srcE(result_srcE),
        .branchD    (branchD),
        .PCsrcE     (PCSrc),
        .PCsrcD     (PCSrcD_Valid),
        .StallF     (HazardStallF),
        .StallD     (StallD),
        .FlushD     (FlushD),
        .FlushE     (FlushE),
        .ForwardA   (ForwardA),
        .ForwardB   (ForwardB),
        .ForwardA_D (ForwardA_D),
        .ForwardB_D (ForwardB_D)
    );

endmodule