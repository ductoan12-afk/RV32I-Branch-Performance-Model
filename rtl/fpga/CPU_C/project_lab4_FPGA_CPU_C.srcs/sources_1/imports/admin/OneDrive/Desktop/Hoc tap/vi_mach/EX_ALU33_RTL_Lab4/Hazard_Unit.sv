`timescale 1ns / 1ps

module Hazard_Unit(
    input  logic [4:0] Rs1D, Rs2D,
    input  logic [4:0] Rs1E, Rs2E,
    input  logic [4:0] RdE, RdM, RdW,
    input  logic       regwriteM, regwriteW, regwriteE,
    input  logic [1:0] result_srcE,
    input  logic       branchD,
    input  logic       PCsrcE,
    input  logic       PCsrcD,

    output logic       StallF, StallD,
    output logic       FlushD, FlushE,
    output logic [1:0] ForwardA, ForwardB,
    output logic [1:0] ForwardA_D, ForwardB_D
);

    logic lwstall;

    logic hitE_rs1, hitM_rs1, hitW_rs1;
    logic hitE_rs2, hitM_rs2, hitW_rs2;

    // EX operand forwarding: MEM takes priority over WB.
    always_comb begin
        if (regwriteM && (RdM != 5'd0) && (RdM == Rs1E))
            ForwardA = 2'b10;
        else if (regwriteW && (RdW != 5'd0) && (RdW == Rs1E))
            ForwardA = 2'b01;
        else
            ForwardA = 2'b00;
    end

    always_comb begin
        if (regwriteM && (RdM != 5'd0) && (RdM == Rs2E))
            ForwardB = 2'b10;
        else if (regwriteW && (RdW != 5'd0) && (RdW == Rs2E))
            ForwardB = 2'b01;
        else
            ForwardB = 2'b00;
    end

    // Stall while the newest load result is still unavailable in EX.
    assign lwstall =
        (result_srcE[0] === 1'b1) &&
        (RdE != 5'd0) &&
        ((RdE == Rs1D) || (RdE == Rs2D));

    // Producer matches for the ID-stage branch operands.
    assign hitE_rs1 = regwriteE && (RdE != 5'd0) && (RdE == Rs1D);
    assign hitM_rs1 = regwriteM && (RdM != 5'd0) && (RdM == Rs1D);
    assign hitW_rs1 = regwriteW && (RdW != 5'd0) && (RdW == Rs1D);

    assign hitE_rs2 = regwriteE && (RdE != 5'd0) && (RdE == Rs2D);
    assign hitM_rs2 = regwriteM && (RdM != 5'd0) && (RdM == Rs2D);
    assign hitW_rs2 = regwriteW && (RdW != 5'd0) && (RdW == Rs2D);

    // ID branch forwarding: 11 = EX, 10 = MEM, 01 = WB, 00 = RF.
    // An EX load match blocks fallback to an older producer.
    always_comb begin
        ForwardA_D = 2'b00;

        if (branchD && (Rs1D != 5'd0)) begin
            if (hitE_rs1) begin
                if (result_srcE[0] === 1'b0)
                    ForwardA_D = 2'b11;
            end
            else if (hitM_rs1)
                ForwardA_D = 2'b10;
            else if (hitW_rs1)
                ForwardA_D = 2'b01;
        end
    end

    always_comb begin
        ForwardB_D = 2'b00;

        if (branchD && (Rs2D != 5'd0)) begin
            if (hitE_rs2) begin
                if (result_srcE[0] === 1'b0)
                    ForwardB_D = 2'b11;
            end
            else if (hitM_rs2)
                ForwardB_D = 2'b10;
            else if (hitW_rs2)
                ForwardB_D = 2'b01;
        end
    end

    // The older EX redirect takes priority over an ID stall.
    // PCsrcD is connected to the qualified PCSrcD_Valid signal.
    assign StallD = lwstall;
    assign StallF = lwstall;
    
    assign FlushD = PCsrcE || PCsrcD;
    assign FlushE = lwstall || PCsrcE;

endmodule