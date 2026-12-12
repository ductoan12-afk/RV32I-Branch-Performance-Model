`timescale 1ns / 1ps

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
    logic wbstall;

    logic hitE_rs1, hitM_rs1, hitW_rs1;
    logic hitE_rs2, hitM_rs2, hitW_rs2;

    // ========================================================
    // 1. EX-STAGE FORWARDING - RS1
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
    // 2. EX-STAGE FORWARDING - RS2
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
    // 3. COMMON LOAD-USE INTERLOCK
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
    // 7. ID-STAGE BRANCH FORWARDING - RS1
    // Priority: EX > MEM > WB > RF
    // ========================================================
    always_comb begin
        ForwardA_D = 2'b00;

        if (branchD && (Rs1D != 5'd0)) begin

            if (hitE_rs1) begin
                if (result_srcE[0] === 1'b0)
                    ForwardA_D = 2'b11;
                else
                    ForwardA_D = 2'b00;
            end

            else if (hitM_rs1)
                ForwardA_D = 2'b10;

            else if (hitW_rs1)
                ForwardA_D = 2'b01;
        end
    end

    // ========================================================
    // 8. ID-STAGE BRANCH FORWARDING - RS2
    // Priority: EX > MEM > WB > RF
    // ========================================================
    always_comb begin
        ForwardB_D = 2'b00;

        if (branchD && (Rs2D != 5'd0)) begin

            if (hitE_rs2) begin
                if (result_srcE[0] === 1'b0)
                    ForwardB_D = 2'b11;
                else
                    ForwardB_D = 2'b00;
            end

            else if (hitM_rs2)
                ForwardB_D = 2'b10;

            else if (hitW_rs2)
                ForwardB_D = 2'b01;
        end
    end

    // ========================================================
    // 9. STALL AND FLUSH CONTROL
    // ========================================================
    assign StallD = (lwstall || wbstall) && !PCsrcE;
    assign StallF = StallD;

    assign FlushD = PCsrcE || PCsrcD;
    assign FlushE = StallD || PCsrcE;

endmodule