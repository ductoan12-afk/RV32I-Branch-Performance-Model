`timescale 1ns / 1ps

// ============================================================
// Hazard Unit - CPU C3 - RF1
// Conditional branch resolution at ID
// EX-to-ID forwarding: DISABLED
// MEM-to-ID forwarding: DISABLED
// WB-to-ID forwarding: ENABLED
// Register File: Posedge + internal WB bypass
// ============================================================

module Hazard_Unit(
    input logic [4:0] Rs1D, Rs2D,
    input logic [4:0] Rs1E, Rs2E,
    input logic [4:0] RdE, RdM, RdW,
    input logic regwriteM, regwriteW, regwriteE,
    input logic [1:0] result_srcE,
    input logic branchD,
    input logic PCsrcE,
    input logic PCsrcD,

    output logic StallF, StallD,
    output logic FlushD, FlushE,
    output logic [1:0] ForwardA, ForwardB,
    output logic [1:0] ForwardA_D, ForwardB_D
);

    logic lwstall;
    logic branchstall;

    logic hitE_rs1, hitM_rs1, hitW_rs1;
    logic hitE_rs2, hitM_rs2, hitW_rs2;

    // ========================================================
    // 1. EX-STAGE FORWARDING - RS1
    // MEM has priority over WB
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

    // ========================================================
    // 2. EX-STAGE FORWARDING - RS2
    // ========================================================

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
    // 3. COMMON LOAD-USE INTERLOCK
    // ========================================================

    assign lwstall =
        (result_srcE[0] === 1'b1) &&
        (RdE != 5'd0) &&
        ((RdE == Rs1D) || (RdE == Rs2D));

    // ========================================================
    // 4. PRODUCER MATCHES - RS1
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

    // ========================================================
    // 5. PRODUCER MATCHES - RS2
    // ========================================================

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

    // ========================================================
    // 6. BRANCH DATA HAZARD - CPU C3
    //
    // EX producer: unavailable
    // MEM producer: unavailable
    // WB producer: available
    //
    // A dependent branch waits until its producer reaches WB.
    // ========================================================

    assign branchstall =
        branchD &&
        (
            hitE_rs1 || hitM_rs1 ||
            hitE_rs2 || hitM_rs2
        );

    // ========================================================
    // 7. ID-STAGE FORWARDING - RS1
    //
    // 00 = Register File
    // 01 = WB
    // 10 = Unused
    // 11 = Unused
    // ========================================================

    always_comb begin
        ForwardA_D = 2'b00;

        if (branchD &&
            !hitE_rs1 &&
            !hitM_rs1 &&
            hitW_rs1)

            ForwardA_D = 2'b01;
    end

    // ========================================================
    // 8. ID-STAGE FORWARDING - RS2
    // ========================================================

    always_comb begin
        ForwardB_D = 2'b00;

        if (branchD &&
            !hitE_rs2 &&
            !hitM_rs2 &&
            hitW_rs2)

            ForwardB_D = 2'b01;
    end

    // ========================================================
    // 9. STALL AND FLUSH CONTROL
    // Older EX redirects have priority over data hazards.
    // ========================================================

    assign StallD =
        (lwstall || branchstall) && !PCsrcE;

    assign StallF = StallD;

    assign FlushD = PCsrcE || PCsrcD;
    assign FlushE = StallD || PCsrcE;

endmodule