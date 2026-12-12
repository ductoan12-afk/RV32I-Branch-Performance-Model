`timescale 1ns / 1ps

// FPGA RTL only. No UART/top-level Clock Wizard or HEX file required.
// EXPECT_FIXED=1: patched RTL. EXPECT_FIXED=0: archived unpatched RTL.
module tb_cpuC_load_use_fix #(
    parameter EXPECT_FIXED = 1
);
    logic clk = 0;
    always #5 clk = ~clk;
    logic cpu_reset = 1, dmem_reset = 1;
    localparam [31:0] NOP = 32'h00000013;
    logic [31:0] IMEM [0:127];
    logic [31:0] InstrF = NOP, PCF, PCNextF, InstrD;
    logic StallF;
    always @(posedge clk) begin
        if (!StallF) begin
            if (PCF[31:2] < 128) InstrF <= IMEM[PCF[8:2]];
            else InstrF <= NOP;
        end
    end

    logic loader_we = 0;
    logic [12:0] loader_addr = 0;
    logic [31:0] loader_data = 0;
    logic [31:0] ALUresultM, WriteDataM, ReadDataM, ALUResultE;
    logic mem_writeM;
    logic [2:0] funct3E, funct3M;
    Data_memory_fpga dmem (
        .clk(clk), .reset(dmem_reset), .we(mem_writeM),
        .A(ALUresultM), .wd(WriteDataM), .funct3(funct3M),
        .A_read(ALUResultE), .funct3_read(funct3E),
        .loader_we(loader_we), .loader_addr(loader_addr),
        .loader_data(loader_data), .RD(ReadDataM)
    );
    logic regwriteD, memwriteD, jumpD, branchD, alu_srcD;
    logic [1:0] result_srcD;
    logic [2:0] ImmSrcD;
    logic [3:0] ALUcontrolD;
    logic ZeroE, LessE, branchE, jumpE, PCSrcE;
    logic [31:0] PCPlus4W_mon;
    logic EqualD, LessSignedD, LessUnsignedD, BranchTakenD, PCSrcD;
    logic BranchResolvedD_mon, BranchTakenD_mon;
    riscv_pipelined dp (
        .clk(clk), .reset(cpu_reset), .PCSrc(PCSrcE),
        .PCF(PCF), .PCNextF(PCNextF), .InstrF(InstrF), .StallF(StallF),
        .ALUresultM(ALUresultM), .WriteDataM(WriteDataM),
        .mem_writeM(mem_writeM), .ReadDataM(ReadDataM),
        .regwriteD(regwriteD), .result_srcD(result_srcD), .memwriteD(memwriteD),
        .jumpD(jumpD), .branchD(branchD), .ALUcontrolD(ALUcontrolD),
        .alu_srcD(alu_srcD), .ImmSrcD(ImmSrcD), .InstrD(InstrD),
        .ZeroE(ZeroE), .LessE(LessE), .ALUResultE(ALUResultE),
        .branchE(branchE), .jumpE(jumpE), .funct3E(funct3E), .funct3M(funct3M),
        .PCPlus4W_mon(PCPlus4W_mon),
        .PCSrcD(PCSrcD), .EqualD(EqualD), .LessSignedD(LessSignedD),
        .LessUnsignedD(LessUnsignedD), .BranchResolvedD_mon(BranchResolvedD_mon),
        .BranchTakenD_mon(BranchTakenD_mon)
    );
    Controller ctrl (
        .opcode(InstrD[6:0]), .funct3D(InstrD[14:12]), .funct7(InstrD[30]),
        .EqualD(EqualD), .LessSignedD(LessSignedD), .LessUnsignedD(LessUnsignedD),
        .BranchTakenD(BranchTakenD), .PCSrcD(PCSrcD),
        .jumpE(jumpE), .regwriteD(regwriteD), .ImmSrcD(ImmSrcD),
        .alu_srcD(alu_srcD), .memwriteD(memwriteD), .result_srcD(result_srcD),
        .branchD(branchD), .jumpD(jumpD), .ALUcontrolD(ALUcontrolD),
        .PCSrcE(PCSrcE)
    );

    function automatic [31:0] addi(input [4:0] rd, rs1, input [11:0] imm);
        addi = {imm,rs1,3'b000,rd,7'b0010011};
    endfunction
    function automatic [31:0] add(input [4:0] rd, rs1, rs2);
        add = {7'b0,rs2,rs1,3'b000,rd,7'b0110011};
    endfunction
    function automatic [31:0] lw(input [4:0] rd, rs1, input [11:0] imm);
        lw = {imm,rs1,3'b010,rd,7'b0000011};
    endfunction
    function automatic [31:0] sw(input [4:0] rs2, rs1, input [11:0] imm);
        sw = {imm[11:5],rs2,rs1,3'b010,imm[4:0],7'b0100011};
    endfunction
    function automatic [31:0] beq(input [4:0] rs1, rs2, input [12:0] imm);
        beq = {imm[12],imm[10:5],rs2,rs1,3'b000,imm[4:1],imm[11],7'b1100011};
    endfunction

    integer passed = 0;
    integer failed = 0;
    task automatic run_case(input integer id);
        integer j, cycles, stalls, pairs, stores, expected_stalls;
        logic [31:0] expected_x6, load_value, consumer;
        bit done, ok;
        begin
            @(negedge clk);
            cpu_reset = 1; dmem_reset = 1; loader_we = 0;
            for (j=0; j<128; j=j+1) IMEM[j] = NOP;
            // Explicit initialization: RF has no CPU reset input.
            IMEM[0] = addi(5,0,17); // stale x5 differs from loaded data
            IMEM[1] = addi(6,0,0);
            IMEM[2] = addi(7,0,3);
            IMEM[3] = addi(10,0,0);
            IMEM[4] = addi(11,0,3); // x11+5=8, aligned word address
            IMEM[5] = addi(31,0,0);
            // Producer at 0x28, consumer at 0x2C.
            IMEM[10] = lw((id==10 ? 5'd0 : 5'd5),10,0);
            load_value = (id==7 || id==8) ? 32'd0 : 32'd9;
            expected_stalls = 1;
            expected_x6 = 0;
            case (id)
                1: begin consumer=add(6,5,7); expected_x6=12; end
                2: begin consumer=add(6,7,5); expected_x6=12; end
                3: begin consumer=addi(6,5,1); expected_x6=10; end
                4: begin consumer=addi(6,0,5); expected_x6=5; expected_stalls=EXPECT_FIXED?0:1; end
                5: begin consumer=lw(6,11,5); expected_x6=42; expected_stalls=EXPECT_FIXED?0:1; end
                6: begin consumer=32'h00028337; expected_x6=32'h00028000; expected_stalls=EXPECT_FIXED?0:1; end // LUI x6,0x28
                7: begin consumer=beq(5,0,12); IMEM[12]=addi(6,0,66); end
                8: begin consumer=beq(0,5,12); IMEM[12]=addi(6,0,66); end
                9: begin consumer=sw(5,10,0); end
                10: begin consumer=add(6,0,7); expected_x6=3; expected_stalls=0; end
                default: $fatal(1,"Invalid case");
            endcase
            IMEM[11] = consumer;
            IMEM[14] = addi(31,0,99); // branch target / completion marker, PC=0x38
            repeat (3) @(posedge clk);
            @(negedge clk);
            dmem_reset=0; loader_we=1; loader_addr=0; loader_data=load_value;
            @(negedge clk);
            loader_addr=2; loader_data=42;
            @(negedge clk);
            loader_we=0; cpu_reset=0;

            cycles=0; stalls=0; pairs=0; stores=0; done=0; ok=1;
            // Sample before posedge NBA updates: signals for the edge just taken.
            while (!done && cycles<100) begin
                @(posedge clk);
                cycles=cycles+1;
                if (dp.PCD===32'h2c && InstrD===consumer) begin
                    if (dp.StallD===1'b1) stalls=stalls+1;
                    else if (dp.StallD!==1'b0) ok=0;
                    if (dp.PCE===32'h28 && dp.result_srcE===2'b01) begin
                        pairs=pairs+1;
                        $display("TEST %0d PAIR: RdE=%0d Rs1D=%0d Rs2D=%0d StallD=%b StallF=%b FlushE=%b",id,dp.RdE,dp.Rs1D,dp.Rs2D,dp.StallD,StallF,dp.FlushE);
                        if (dp.StallD !== (expected_stalls!=0) ||
                            StallF !== (expected_stalls!=0) ||
                            dp.FlushE !== (expected_stalls!=0)) ok=0;
                    end
                end
                if (mem_writeM===1'b1) begin
                    stores=stores+1;
                    if (id!=9 || ALUresultM!==32'd0 || WriteDataM!==32'd9) ok=0;
                end
                if (PCPlus4W_mon===32'h3c) done=1;
            end
            // RF is written at preceding falling edge; marker is now in WB.
            if (!done || pairs!=1 || stalls!=expected_stalls ||
                stores!=(id==9 ? 1 : 0) ||
                dp.Register_fileD.register[6]!==expected_x6 ||
                dp.Register_fileD.register[5]!==((id==10)?32'd17:load_value) ||
                dp.Register_fileD.register[0]!==32'd0 ||
                dp.Register_fileD.register[31]!==32'd99) ok=0;
            if (ok) begin
                passed=passed+1;
                $display("[PASS] TEST %0d stalls=%0d expected=%0d x6=%08h cycles=%0d",id,stalls,expected_stalls,dp.Register_fileD.register[6],cycles);
            end else begin
                failed=failed+1;
                $display("[FAIL] TEST %0d stalls=%0d expected=%0d pairs=%0d stores=%0d done=%b x6=%08h expected_x6=%08h x5=%08h x31=%08h",id,stalls,expected_stalls,pairs,stores,done,dp.Register_fileD.register[6],expected_x6,dp.Register_fileD.register[5],dp.Register_fileD.register[31]);
            end
        end
    endtask

    integer t;
    initial begin
        for (t=1;t<=10;t=t+1) run_case(t);
        $display("CPU C LOAD-USE SUMMARY: %0d/10 PASS, %0d FAIL (EXPECT_FIXED=%0d)",passed,failed,EXPECT_FIXED);
        if (failed!=0) $fatal(1,"Load-use regression failed");
        $finish;
    end
    initial begin
        #200000;
        $fatal(1,"Global simulation timeout");
    end
endmodule
