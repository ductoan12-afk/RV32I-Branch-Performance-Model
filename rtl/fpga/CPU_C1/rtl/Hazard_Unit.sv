
`timescale 1ns / 1ps

// ============================================================
// Hazard Unit - CPU C1
// Conditional branch resolution at ID
// EX-to-ID forwarding: DISABLED
// MEM-to-ID forwarding: ENABLED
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
    // Unchanged from CPU C.
    // ========================================================

    assign lwstall =
        (result_srcE[0] === 1'b1) &&
        (RdE != 5'd0) &&
        ((RdE == Rs1D) || (RdE == Rs2D));

    // ========================================================
    // 3. BRANCH DATA HAZARD - CPU C1
    // An EX producer cannot forward directly to ID.
    // ========================================================

    assign branchstall =
        branchD &&
        regwriteE &&
        (RdE != 5'd0) &&
        ((RdE == Rs1D) || (RdE == Rs2D));

    // Older EX jump redirects take priority over stalls.

    assign StallD = (lwstall || branchstall) && !PCsrcE;
    assign StallF = StallD;

    // ========================================================
    // 4. ID-STAGE FORWARDING - RS1
    //
    // 00 = Register File
    // 01 = WB
    // 10 = MEM
    // 11 = Unused
    // ========================================================

    always_comb begin
        ForwardA_D = 2'b00;

        if (branchD && (Rs1D != 5'd0)) begin

            // Newest producer is in EX.
            // Its result is unavailable to ID.
            // branchstall prevents branch resolution.
            if (regwriteE &&
                (RdE != 5'd0) &&
                (RdE == Rs1D)) begin

                ForwardA_D = 2'b00;

            end
            else if (regwriteM &&
                     (RdM != 5'd0) &&
                     (RdM == Rs1D)) begin

                ForwardA_D = 2'b10;

            end
            else if (regwriteW &&
                     (RdW != 5'd0) &&
                     (RdW == Rs1D)) begin

                ForwardA_D = 2'b01;

            end
        end
    end

    // ========================================================
    // 5. ID-STAGE FORWARDING - RS2
    // ========================================================

    always_comb begin
        ForwardB_D = 2'b00;

        if (branchD && (Rs2D != 5'd0)) begin

            // Newest producer is in EX.
            // Wait until it reaches MEM.
            if (regwriteE &&
                (RdE != 5'd0) &&
                (RdE == Rs2D)) begin

                ForwardB_D = 2'b00;

            end
            else if (regwriteM &&
                     (RdM != 5'd0) &&
                     (RdM == Rs2D)) begin

                ForwardB_D = 2'b10;

            end
            else if (regwriteW &&
                     (RdW != 5'd0) &&
                     (RdW == Rs2D)) begin

                ForwardB_D = 2'b01;

            end
        end
    end

    // ========================================================
    // 6. PIPELINE FLUSH CONTROL
    // ========================================================

    assign FlushD = PCsrcE || PCsrcD;
    assign FlushE = StallD || PCsrcE;

endmodule
