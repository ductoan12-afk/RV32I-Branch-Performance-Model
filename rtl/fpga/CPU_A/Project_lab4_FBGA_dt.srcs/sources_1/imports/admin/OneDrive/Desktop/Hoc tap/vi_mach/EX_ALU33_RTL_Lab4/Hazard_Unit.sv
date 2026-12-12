`timescale 1ns / 1ps

module Hazard_Unit(
    input logic [4:0] Rs1D, Rs2D,
    input logic [4:0] Rs1E, Rs2E,
    input logic [4:0] RdE, RdM, RdW,
    input logic regwriteM, regwriteW, regwriteE,
    input logic [1:0] result_srcE,
    input logic PCsrcE,

    output logic StallF, StallD,
    output logic FlushD, FlushE,
    output logic [1:0] ForwardA, ForwardB
);

    logic lwstall;
    logic wbstall;

    logic hitE_rs1, hitM_rs1, hitW_rs1;
    logic hitE_rs2, hitM_rs2, hitW_rs2;

    // ========================================================
    // 1. EX FORWARDING - RS1 (UNCHANGED)
    // ========================================================
    always_comb begin
        if (regwriteM && (RdM != 5'd0) &&
            (RdM == Rs1E))
            ForwardA = 2'b10;

        else if (regwriteW && (RdW != 5'd0) &&
                 (RdW == Rs1E))
            ForwardA = 2'b01;

        else
            ForwardA = 2'b00;
    end

    // ========================================================
    // 2. EX FORWARDING - RS2 (UNCHANGED)
    // ========================================================
    always_comb begin
        if (regwriteM && (RdM != 5'd0) &&
            (RdM == Rs2E))
            ForwardB = 2'b10;

        else if (regwriteW && (RdW != 5'd0) &&
                 (RdW == Rs2E))
            ForwardB = 2'b01;

        else
            ForwardB = 2'b00;
    end

    // ========================================================
    // 3. LOAD-USE HAZARD (UNCHANGED)
    // ========================================================
    assign lwstall =
        (result_srcE[0] === 1'b1) &&
        (RdE != 5'd0) &&
        ((RdE == Rs1D) || (RdE == Rs2D));

    // ========================================================
    // 4. PRODUCER MATCHES - RS1
    // ========================================================
    assign hitE_rs1 = regwriteE &&
                      (RdE != 5'd0) && (RdE == Rs1D);

    assign hitM_rs1 = regwriteM &&
                      (RdM != 5'd0) && (RdM == Rs1D);

    assign hitW_rs1 = regwriteW &&
                      (RdW != 5'd0) && (RdW == Rs1D);

    // ========================================================
    // 5. PRODUCER MATCHES - RS2
    // ========================================================
    assign hitE_rs2 = regwriteE &&
                      (RdE != 5'd0) && (RdE == Rs2D);

    assign hitM_rs2 = regwriteM &&
                      (RdM != 5'd0) && (RdM == Rs2D);

    assign hitW_rs2 = regwriteW &&
                      (RdW != 5'd0) && (RdW == Rs2D);

    assign StallD = lwstall && !PCsrcE;

    // ========================================================
    // 7. STALL AND FLUSH CONTROL
    // Older EX redirect has priority
    // ========================================================
    assign StallD = (lwstall || wbstall) && !PCsrcE;
    assign StallF = StallD;

    assign FlushD = PCsrcE;
    assign FlushE = StallD || PCsrcE;

endmodule