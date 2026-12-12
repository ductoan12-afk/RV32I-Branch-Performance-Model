`timescale 1ns / 1ps

// CPU A or C FPGA RTL: test the REAL rv32i_top_mmio_demo counters.
// Temporarily set PERF_USE_MARKERS=0 and PERF_TARGET_INSTR=16 in top.
// START/STOP stores are ordinary retired instructions in this mode.
// Simulation-only: bypass Clock Wizard output, CPU reset and memory read
// outputs. The real datapath, controller, marker decode and counters run.
// Keep the FPGA IP simulation sources available for top elaboration.
module tb_stall_counter_synthetic;
    logic clk = 0;
    logic sysclk = 0;
    logic reset = 1;
    always #5 clk = ~clk;
    always #2.5 sysclk = ~sysclk;
    wire [15:0] led;
    wire uart_tx;
    rv32i_top_mmio_demo dut (
        .clk_p(sysclk), .clk_n(~sysclk), .reset(reset),
        .sw(16'd0), .btn(4'd0), .uart_rx(1'b1),
        .led(led), .uart_tx(uart_tx)
    );

    localparam [31:0] NOP = 32'h00000013;
    logic [31:0] imem [0:127];
    logic [31:0] instr_model = NOP;
    logic [31:0] data_model = 0;

    // Synchronous instruction read, held on fetch stall, as in FPGA BRAM.
    always @(posedge clk) begin
        if (dut.fetch_stall === 1'b0) begin
            if (dut.PCF[31:2] < 128)
                instr_model <= imem[dut.PCF[8:2]];
            else instr_model <= NOP;
        end
        // Data BRAM read address comes from EX; result is present in MEM.
        case (dut.ALUResultE)
            32'd0:  data_model <= 32'd9;
            32'd4:  data_model <= 32'd0;
            32'd8:  data_model <= 32'd2;
            32'd12: data_model <= 32'd1;
            default: data_model <= 32'd0;
        endcase
    end

    function automatic [31:0] addi(input [4:0] rd,rs1,input [11:0] imm);
        addi={imm,rs1,3'b000,rd,7'b0010011};
    endfunction
    function automatic [31:0] add(input [4:0] rd,rs1,rs2);
        add={7'b0,rs2,rs1,3'b000,rd,7'b0110011};
    endfunction
    function automatic [31:0] lw(input [4:0] rd,rs1,input [11:0] imm);
        lw={imm,rs1,3'b010,rd,7'b0000011};
    endfunction
    function automatic [31:0] sw(input [4:0] rs2,rs1,input [11:0] imm);
        sw={imm[11:5],rs2,rs1,3'b010,imm[4:0],7'b0100011};
    endfunction
    function automatic [31:0] beq(input [4:0] rs1,rs2,input [12:0] imm);
        beq={imm[12],imm[10:5],rs2,rs1,3'b000,imm[4:1],imm[11],7'b1100011};
    endfunction

    function automatic integer expected_stall(input integer idx);
        case(idx)
            5,7,9,13,17,20,22: expected_stall=1;
            default: expected_stall=0;
        endcase
    endfunction

    integer observed_stalls [0:127];
    integer next_idx, idx, d_idx, k, cycles;
    integer exp_retired, exp_branches, exp_taken, exp_stalls, exp_branch_stalls;
    integer exp_cycles;
    bit active_ref, done_ref, seen_finish;
    logic [31:0] pc_w;
    initial begin
        for(k=0;k<128;k=k+1) begin
            imem[k]=NOP;
            observed_stalls[k]=0;
        end
        imem[0]=32'h10000a37;       // LUI x20,0x10000
        imem[1]=addi(21,0,1);
        imem[2]=addi(22,0,2);
        imem[3]=addi(31,0,0);
        imem[4]=lw(5,0,0);
        imem[5]=add(6,5,0);         // stall before START store, included
        imem[6]=lw(21,0,12);
        imem[7]=sw(21,20,20);       // START store stalls, included
        imem[8]=lw(5,0,0);
        imem[9]=add(6,5,0);         // nonbranch stall, included
        imem[10]=lw(5,0,0);
        imem[11]=addi(7,0,5);       // false dependency, no stall
        imem[12]=lw(5,0,4);
        imem[13]=beq(5,0,12);       // branch stall, TAKEN -> index 16
        imem[14]=addi(31,0,66);     // wrong path
        imem[15]=addi(31,0,77);     // wrong path
        imem[16]=lw(5,0,0);
        imem[17]=beq(0,5,12);       // final counted branch stall, NOT TAKEN
        imem[18]=addi(8,0,8);
        imem[19]=lw(22,0,8);
        imem[20]=sw(22,20,20);      // STOP store after perf_done, excluded
        imem[21]=lw(5,0,0);
        imem[22]=add(9,5,0);        // stall after perf_done, excluded
        imem[23]=addi(31,0,99);     // completion marker for this testbench

        // The four overrides do NOT replace the counters or hazard logic.
        force dut.clk_cpu = clk;
        force dut.cpu_reset = reset;
        force dut.InstrF = instr_model;
        force dut.ReadDataM = data_model;
        if (dut.PERF_USE_MARKERS !== 1'b0 || dut.PERF_TARGET_INSTR !== 32'd16)
            $fatal(1,"Set PERF_USE_MARKERS=0 and PERF_TARGET_INSTR=16 for this test");

        repeat(5) @(negedge clk);
        #1;
        reset=0;
        next_idx=0; cycles=0; active_ref=0; done_ref=0; seen_finish=0;
        exp_retired=0; exp_branches=0; exp_taken=0;
        exp_stalls=0; exp_branch_stalls=0; exp_cycles=0;

        // Sample pre-NBA at the rising edge, exactly as the real counters do.
        // The independent scoreboard uses the expected PC stream, not DUT
        // metadata, to calculate all event counts.
        while (!seen_finish && cycles<160) begin
            @(posedge clk);
            cycles=cycles+1;
            if (dut.Datapath.StallD === 1'b1) begin
                if (dut.Datapath.PCPlus4D === 32'd0)
                    $fatal(1,"Unexpected stall on invalid ID");
                d_idx=dut.Datapath.PCD >> 2;
                if (d_idx<0 || d_idx>23)
                    $fatal(1,"Unexpected stall PC=%08h",dut.Datapath.PCD);
                observed_stalls[d_idx]=observed_stalls[d_idx]+1;
            end
            pc_w=dut.PCPlus4W_mon;
            if ($isunknown(pc_w)) $fatal(1,"Unknown PCPlus4W_mon");
            if (pc_w!=0) begin
                idx=(pc_w-4)>>2;
                if (idx!=next_idx)
                    $fatal(1,"Retire order: expected index %0d got %0d",next_idx,idx);
                if (observed_stalls[idx]!=expected_stall(idx))
                    $fatal(1,"ID stall mismatch index=%0d actual=%0d expected=%0d",idx,observed_stalls[idx],expected_stall(idx));
                if ({30'd0, dut.StallCyclesW_mon} !== expected_stall(idx))
                    $fatal(1,"WB metadata mismatch index=%0d got=%0d expected=%0d",idx,dut.StallCyclesW_mon,expected_stall(idx));
                $display("[WB] PC=%08h ID_stalls=%0d WB_metadata=%0d",pc_w-4,observed_stalls[idx],dut.StallCyclesW_mon);
                if (idx==13) next_idx=16; else next_idx=idx+1;
                if (idx==23) seen_finish=1;
            end else begin
                idx=-1;
                if (dut.StallCyclesW_mon !== 2'd0)
                    $fatal(1,"Nonzero metadata on WB bubble");
            end
            if (dut.perf_start_w !== (idx==7) || dut.perf_stop_w !== (idx==20))
                $fatal(1,"Marker alignment mismatch at idx=%0d",idx);
            // Independent reference: count all cycles from reset release
            // through the 16th retirement (index 17), inclusive.
            // START/STOP markers must not affect synthetic counters.
            if (!done_ref) begin
                exp_cycles=exp_cycles+1;
                if (idx>=0) begin
                    exp_retired=exp_retired+1;
                    exp_stalls=exp_stalls+expected_stall(idx);
                    if (idx==13 || idx==17) begin
                        exp_branches=exp_branches+1;
                        exp_branch_stalls=exp_branch_stalls+expected_stall(idx);
                        if(idx==13) exp_taken=exp_taken+1;
                    end
                    if (exp_retired==16) begin
                        if (idx!=17) $fatal(1,"Wrong final retirement index");
                        done_ref=1;
                    end
                end
            end
            #1; // compare real top counters after nonblocking updates
            if (dut.perf_retired_count !== exp_retired ||
                dut.perf_branch_count !== exp_branches ||
                dut.perf_taken_count !== exp_taken ||
                dut.perf_stall_count !== exp_stalls ||
                dut.perf_branch_stall_count !== exp_branch_stalls ||
                dut.perf_cycle_count !== exp_cycles ||
                dut.perf_active !== active_ref || dut.perf_done !== done_ref)
                $fatal(1,"Counter mismatch cycle=%0d idx=%0d: retired=%0d/%0d branches=%0d/%0d taken=%0d/%0d stall=%0d/%0d branch_stall=%0d/%0d cycles=%0d/%0d",cycles,idx,dut.perf_retired_count,exp_retired,dut.perf_branch_count,exp_branches,dut.perf_taken_count,exp_taken,dut.perf_stall_count,exp_stalls,dut.perf_branch_stall_count,exp_branch_stalls,dut.perf_cycle_count,exp_cycles);
        end
        if (!seen_finish || !done_ref) $fatal(1,"Completion timeout");
        if (exp_retired!=16 || exp_branches!=2 || exp_taken!=1 ||
            exp_stalls!=5 || exp_branch_stalls!=2)
            $fatal(1,"Final reference count mismatch");
        if (dut.Datapath.Register_fileD.register[6] !== 32'd9 ||
            dut.Datapath.Register_fileD.register[7] !== 32'd5 ||
            dut.Datapath.Register_fileD.register[8] !== 32'd8 ||
            dut.Datapath.Register_fileD.register[9] !== 32'd9 ||
            dut.Datapath.Register_fileD.register[31] !== 32'd99 ||
            dut.Datapath.Register_fileD.register[0] !== 32'd0)
            $fatal(1,"Final register check failed");
        $display("[PASS] WB stall metadata and exact 16-retirement boundary checks");
        $display("[PASS] Counter freeze after perf_done and functional checks");
        $display("SYNTHETIC STALL COUNTER SUMMARY: retired=%0d branch=%0d taken=%0d stall=%0d branch_stall=%0d cycles=%0d",dut.perf_retired_count,dut.perf_branch_count,dut.perf_taken_count,dut.perf_stall_count,dut.perf_branch_stall_count,dut.perf_cycle_count);
        $display("SYNTHETIC STALL COUNTER: PASS");
        $finish;
    end
    initial begin
        #50000;
        $fatal(1,"Global simulation timeout");
    end
endmodule
