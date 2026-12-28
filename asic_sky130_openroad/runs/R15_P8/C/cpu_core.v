module cpu_core(input clk, input reset,
  input [31:0] InstrF,
  input [31:0] ReadDataM,
  output [31:0] PCF,
  output [31:0] PCNextF,
  output  StallF,
  output [31:0] ALUresultM,
  output [31:0] WriteDataM,
  output  mem_writeM,
  output  ZeroE,
  output  LessE,
  output [31:0] ALUResultE,
  output  branchE,
  output [2:0] funct3E,
  output [2:0] funct3M);
  wire  PCSrcE;
  wire  PCSrcD;
  wire  regwriteD;
  wire [1:0] result_srcD;
  wire  memwriteD;
  wire  jumpD;
  wire  branchD;
  wire [3:0] ALUcontrolD;
  wire  alu_srcD;
  wire [2:0] ImmSrcD;
  wire [31:0] InstrD;
  wire  jumpE;
  wire  EqualD;
  wire  LessSignedD;
  wire  LessUnsignedD;
  wire  BranchTakenD;
  riscv_pipelined Datapath(.clk(clk), .reset(reset), .PCSrc(PCSrcE), .PCSrcD(PCSrcD), .PCF(PCF), .PCNextF(PCNextF), .InstrF(InstrF), .StallF(StallF), .ALUresultM(ALUresultM), .WriteDataM(WriteDataM), .mem_writeM(mem_writeM), .ReadDataM(ReadDataM), .regwriteD(regwriteD), .result_srcD(result_srcD), .memwriteD(memwriteD), .jumpD(jumpD), .branchD(branchD), .ALUcontrolD(ALUcontrolD), .alu_srcD(alu_srcD), .ImmSrcD(ImmSrcD), .InstrD(InstrD), .ZeroE(ZeroE), .LessE(LessE), .ALUResultE(ALUResultE), .branchE(branchE), .jumpE(jumpE), .funct3E(funct3E), .funct3M(funct3M), .EqualD(EqualD), .LessSignedD(LessSignedD), .LessUnsignedD(LessUnsignedD), .PCPlus4W_mon(), .BranchResolvedD_mon(), .BranchTakenD_mon(), .StallCyclesW_mon());
  Controller Controller_unit(.opcode(InstrD[6:0]), .funct3D(InstrD[14:12]), .funct7(InstrD[30]), .EqualD(EqualD), .LessSignedD(LessSignedD), .LessUnsignedD(LessUnsignedD), .jumpE(jumpE), .regwriteD(regwriteD), .ImmSrcD(ImmSrcD), .alu_srcD(alu_srcD), .memwriteD(memwriteD), .result_srcD(result_srcD), .branchD(branchD), .jumpD(jumpD), .ALUcontrolD(ALUcontrolD), .BranchTakenD(BranchTakenD), .PCSrcD(PCSrcD), .PCSrcE(PCSrcE));
endmodule
