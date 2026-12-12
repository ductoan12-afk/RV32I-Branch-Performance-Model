
`timescale 1ns / 1ps

// ============================================================
// Hazard Unit - CPU C2
// Conditional branch resolution at ID
// EX-to-ID forwarding: ENABLED
// MEM-to-ID forwarding: DISABLED
// WB-to-ID forwarding: ENABLED
// ============================================================

module Hazard_Unit(
    // Inputs
    input logic [4:0] Rs1D, Rs2D,
    input logic [4:0] Rs1E, Rs2E,
    input logic [4:0] RdE, RdM, RdW,
    input logic regwriteM, regwriteW, regwriteE,
    input logic [1:0] result_srcE,
    input logic branchD,
    input logic PCsrcE,
    input logic PCsrcD,

    // Outputs
    output logic StallF, StallD,
    output logic FlushD, FlushE,
    output logic [1:0] ForwardA, ForwardB,
    output logic [1:0] ForwardA_D, ForwardB_D
);

    logic lwstall;
    logic branchstall;
    logic branchstall_rs1;
    logic branchstall_rs2;

    logic hitE_rs1, hitM_rs1, hitW_rs1;
    logic hitE_rs2, hitM_rs2, hitW_rs2;

    logic ex_result_ready;

    // ========================================================
    // 1. EX-STAGE FORWARDING
    // Unchanged: MEM has priority over WB.
    // ========================================================

    always_comb begin
        if (regwriteM &&
            (RdM != 5'd0) &&
            (RdM == Rs1E))
            ForwardA = 2'b10;

        else if (regwriteW &&
                 (RdW != 5'd0) &&
                 (RdW == Rs1E))
            ForwardA = 2'b01;

        else
            ForwardA = 2'b00;
    end

    always_comb begin
        if (regwriteM &&
            (RdM != 5'd0) &&
            (RdM == Rs2E))
            ForwardB = 2'b10;

        else if (regwriteW &&
                 (RdW != 5'd0) &&
                 (RdW == Rs2E))
            ForwardB = 2'b01;

        else
            ForwardB = 2'b00;
    end

    // ========================================================
    // 2. COMMON LOAD-USE HAZARD
    // ========================================================

    assign lwstall =
        (result_srcE[0] === 1'b1) &&
        (RdE != 5'd0) &&
        ((RdE == Rs1D) || (RdE == Rs2D));

    // ========================================================
    // 3. PRODUCER MATCHING FOR BRANCH RS1 AND RS2
    // ========================================================

    assign hitE_rs1 =
        regwriteE &&
        (RdE != 5'd0) &&
        (RdE == Rs1D);

    assign hitM_rs1 =
        regwriteM &&
        (RdM != 5'd0) &&
        (RdM == Rs1D);

    assign hitW_rs1 =
        regwriteW &&
        (RdW != 5'd0) &&
        (RdW == Rs1D);

    assign hitE_rs2 =
        regwriteE &&
        (RdE != 5'd0) &&
        (RdE == Rs2D);

    assign hitM_rs2 =
        regwriteM &&
        (RdM != 5'd0) &&
        (RdM == Rs2D);

    assign hitW_rs2 =
        regwriteW &&
        (RdW != 5'd0) &&
        (RdW == Rs2D);

    // Only ALU-class results are available through ALUResultE.
    // 00 = ALU result
    // 01 = Load data
    // 10 = PC+4 (link result)

    assign ex_result_ready =
        (result_srcE === 2'b00);

    // ========================================================
    // 4. BRANCH STALL LOGIC - CPU C2
    //
    // Newest producer priority: EX > MEM > WB.
    //
    // EX ALU producer : ready
    // EX load/link    : unavailable
    // MEM producer    : unavailable
    // WB producer     : ready
    // ========================================================

    assign branchstall_rs1 =
        hitE_rs1 ? !ex_result_ready : hitM_rs1;

    assign branchstall_rs2 =
        hitE_rs2 ? !ex_result_ready : hitM_rs2;

    assign branchstall =
        branchD &&
        (branchstall_rs1 || branchstall_rs2);

    // Older EX redirects have priority over data hazards.

    assign StallD =
        (lwstall || branchstall) && !PCsrcE;

    assign StallF = StallD;

    // ========================================================
    // 5. ID-STAGE FORWARDING - RS1
    //
    // 00 = Register File
    // 01 = WB
    // 10 = EX
    // 11 = Unused
    // ========================================================

    always_comb begin
        ForwardA_D = 2'b00;

        if (branchD && (Rs1D != 5'd0)) begin

            if (hitE_rs1) begin

                if (ex_result_ready)
                    ForwardA_D = 2'b10;
                else
                    ForwardA_D = 2'b00;

            end
            else if (hitM_rs1) begin

                // MEM-to-ID path is disabled.
                // Do not select an older WB producer.
                ForwardA_D = 2'b00;

            end
            else if (hitW_rs1) begin

                ForwardA_D = 2'b01;

            end
        end
    end

    // ========================================================
    // 6. ID-STAGE FORWARDING - RS2
    // ========================================================

    always_comb begin
        ForwardB_D = 2'b00;

        if (branchD && (Rs2D != 5'd0)) begin

            if (hitE_rs2) begin

                if (ex_result_ready)
                    ForwardB_D = 2'b10;
                else
                    ForwardB_D = 2'b00;

            end
            else if (hitM_rs2) begin

                // MEM-to-ID path is disabled.
                // Wait until the producer reaches WB.
                ForwardB_D = 2'b00;

            end
            else if (hitW_rs2) begin

                ForwardB_D = 2'b01;

            end
        end
    end

    // ========================================================
    // 7. PIPELINE FLUSH CONTROL
    // ========================================================

    assign FlushD = PCsrcE || PCsrcD;
    assign FlushE = StallD || PCsrcE;

endmodule
