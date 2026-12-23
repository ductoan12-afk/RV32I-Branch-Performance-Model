`timescale 1ns / 1ps

// CPU C3, FPGA top, posedge RF. Run with PERF_USE_MARKERS=1.
// Real CPU/Controller/counters; synchronous IMEM and DMEM read models.
// Keep the FPGA IP simulation sources available, as in tb_cpuC_stall_counter.
module tb_cpuC3_interaction_all;
    logic clk = 0, sysclk = 0, reset = 1;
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
    localparam integer START_IDX=10, ROI_IDX=11, TESTS=18;
    logic [31:0] imem [0:127];
    logic [31:0] instr_model = NOP, data_model = 0;
    always @(posedge clk) begin
        if (dut.fetch_stall === 1'b0) begin
            if (dut.PCF[31:2] < 128) instr_model <= imem[dut.PCF[8:2]];
            else instr_model <= NOP;
        end
        case (dut.ALUResultE)
            32'd0: data_model <= 32'd9;
            32'd4: data_model <= 32'd0;
            32'd8: data_model <= 32'd2;
            32'd12: data_model <= 32'd1;
            32'd16: data_model <= 32'd42;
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
    function automatic [31:0] jal(input [4:0] rd,input [20:0] imm);
        jal={imm[20],imm[10:1],imm[11],imm[19:12],rd,7'b1101111};
    endfunction
    function automatic [31:0] jalr(input [4:0] rd,rs1,input [11:0] imm);
        jalr={imm,rs1,3'b000,rd,7'b1100111};
    endfunction

    // Independent, manually specified oracle indexed by instruction PC.
    integer es[0:127], obs[0:127], nxt[0:127], seen_b[0:127];
    bit is_b[0:127], taken_b[0:127], is_j[0:127];
    logic [31:0] op1[0:127], op2[0:127];
    bit check_reg[0:31];
    logic [31:0] reg_value[0:31];
    integer p, stop_idx, finish_idx, expect_stores, expect_jump_conflict;
    integer passed=0;
    string test_name;

    task automatic emit(input logic [31:0] word_in,input integer stall_in);
        begin
            imem[p]=word_in; es[p]=stall_in; p=p+1;
        end
    endtask
    task automatic expect_reg(input integer r,input logic [31:0] v);
        begin check_reg[r]=1; reg_value[r]=v; end
    endtask
    task automatic emit_beq(input [4:0] a,b,input logic [31:0] va,vb,
                            input bit t,input integer s);
        integer q;
        begin
            q=p;
            emit(beq(a,b,13'd12),s);
            is_b[q]=1; taken_b[q]=t; op1[q]=va; op2[q]=vb;
            if (t) begin
                nxt[q]=q+3;
                emit(addi(31,0,66),0); // wrong path must not retire
                emit(addi(31,0,77),0);
            end
        end
    endtask
    task automatic emit_jump(input bit indirect);
        integer q;
        logic [11:0] target_addr;
        begin
            q=p;
            target_addr=4*(q+3);
            if (indirect) emit(jalr(5,10,target_addr),0);
            else emit(jal(5,21'd12),0);
            is_j[q]=1; nxt[q]=q+3;
            // Wrong-path BEQ depends on the link destination in EX.
            emit(beq(5,0,13'd12),0);
            emit(addi(31,0,77),0);
            expect_jump_conflict=1;
            expect_reg(5,4*(q+1));
        end
    endtask

    task automatic build_case(input integer id);
        integer j;
        begin
            for(j=0;j<128;j=j+1) begin
                imem[j]=NOP; es[j]=0; obs[j]=0; nxt[j]=j+1;
                is_b[j]=0; taken_b[j]=0; is_j[j]=0; seen_b[j]=0;
                op1[j]=0; op2[j]=0;
            end
            for(j=0;j<32;j=j+1) begin check_reg[j]=0; reg_value[j]=0; end
            expect_stores=0; expect_jump_conflict=0;
            // RF is not reset by CPU reset: initialize all used operands.
            p=0;
            emit(32'h10000a37,0); // LUI x20,0x10000
            emit(addi(5,0,17),0);
            emit(addi(6,0,0),0);
            emit(addi(7,0,3),0);
            emit(addi(10,0,0),0);
            emit(addi(11,0,11),0); // x11+5=16
            emit(addi(31,0,0),0);
            emit(lw(18,0,0),0);
            emit(add(19,18,0),1); // pre-START stall, excluded
            emit(lw(21,0,12),0);
            emit(sw(21,20,20),1); // START itself stalls, excluded
            if(p!=ROI_IDX) $fatal(1,"Bad prefix");
            expect_reg(0,0); expect_reg(31,99); expect_reg(19,9);
            case(id)
                1: begin test_name="Load-use RS1"; emit(lw(5,0,0),0); emit(add(6,5,7),1); expect_reg(6,12); expect_reg(5,9); end
                2: begin test_name="Load-use RS2"; emit(lw(5,0,0),0); emit(add(6,7,5),1); expect_reg(6,12); expect_reg(5,9); end
                3: begin test_name="Load-use ADDI"; emit(lw(5,0,0),0); emit(addi(6,5,1),1); expect_reg(6,10); expect_reg(5,9); end
                4: begin test_name="False dependency ADDI"; emit(lw(5,0,0),0); emit(addi(6,0,5),0); expect_reg(6,5); expect_reg(5,9); end
                5: begin test_name="False dependency LW"; emit(lw(5,0,0),0); emit(lw(6,11,5),0); expect_reg(6,42); expect_reg(5,9); end
                6: begin test_name="False dependency LUI"; emit(lw(5,0,0),0); emit(32'h00028337,0); expect_reg(6,32'h00028000); expect_reg(5,9); end
                7: begin test_name="Load-branch RS1"; emit(lw(5,0,4),0); emit_beq(5,0,0,0,1,2); expect_reg(5,0); end
                8: begin test_name="Load-branch RS2"; emit(lw(5,0,4),0); emit_beq(0,5,0,0,1,2); expect_reg(5,0); end
                9: begin test_name="Load-store data"; emit(lw(5,0,0),0); emit(sw(5,0,0),1); expect_stores=1; expect_reg(5,9); end
                10: begin test_name="Load x0"; emit(lw(0,0,0),0); emit(add(6,0,7),0); expect_reg(6,3); expect_reg(5,17); end
                11: begin test_name="Dual dependency"; emit(addi(5,0,9),0); emit(addi(6,0,9),0); emit_beq(5,6,9,9,1,2); expect_reg(5,9); expect_reg(6,9); end
                12: begin test_name="Newest producer priority"; emit(addi(5,0,0),0); emit(addi(5,0,9),0); emit_beq(5,0,9,0,0,2); expect_reg(5,9); end
                13: begin test_name="Data interaction independent"; emit(lw(5,0,0),0); emit(addi(6,0,1),0); emit_beq(5,0,9,0,0,1); expect_reg(6,1); end
                14: begin test_name="Data interaction dependent"; emit(lw(5,0,0),0); emit(addi(6,5,1),1); emit_beq(5,0,9,0,0,0); expect_reg(6,10); end
                15: begin test_name="Control interaction NT"; emit(addi(5,0,9),0); emit_beq(7,0,3,0,0,0); emit_beq(5,0,9,0,0,1); expect_reg(5,9); end
                16: begin test_name="Control interaction T"; emit(addi(5,0,9),0); emit_beq(0,0,0,0,1,0); emit_beq(5,0,9,0,0,0); expect_reg(5,9); end
                17: begin test_name="JAL priority"; emit_jump(0); emit(addi(6,5,0),0); expect_reg(6,reg_value[5]); end
                18: begin test_name="JALR priority"; emit_jump(1); emit(addi(6,5,0),0); expect_reg(6,reg_value[5]); end
                default: $fatal(1,"Bad test ID");
            endcase
            emit(lw(22,0,8),0); // last ROI instruction
            stop_idx=p;
            emit(sw(22,20,20),1); // STOP stall counts in time, not stall counter
            emit(lw(18,0,0),0);
            emit(add(19,18,0),1); // post-STOP stall, excluded
            finish_idx=p;
            emit(addi(31,0,99),0);
        end
    endtask

    task automatic run_case(input integer id);
        integer idx,d_idx,next_idx,cycles,j,stores,jump_conflicts;
        integer n,b,t,s,bs,c,formula_c,oracle_n,oracle_b,oracle_t,oracle_s,oracle_bs,oracle_j;
        bit active_ref,done_ref,finished;
        logic [31:0] pc_w;
        begin
            @(negedge clk); reset=1;
            build_case(id);
            repeat(5) @(negedge clk);
            #1; reset=0;
            // Derive ROI totals from the manually specified correct path.
            oracle_n=0; oracle_b=0; oracle_t=0; oracle_s=0; oracle_bs=0; oracle_j=0;
            j=ROI_IDX;
            while(j<stop_idx) begin
                oracle_n=oracle_n+1; oracle_s=oracle_s+es[j];
                if(is_b[j]) begin
                    oracle_b=oracle_b+1; oracle_bs=oracle_bs+es[j];
                    if(taken_b[j]) oracle_t=oracle_t+1;
                end
                if(is_j[j]) oracle_j=oracle_j+1;
                j=nxt[j];
            end
            // FPGA C3: conditional taken penalty=2, JAL/JALR penalty=3.
            // START and STOP excluded, STOP stall included in elapsed cycles.
            formula_c=oracle_n+oracle_s+es[stop_idx]+2*oracle_t+3*oracle_j;
            next_idx=0; cycles=0; stores=0; jump_conflicts=0;
            n=0; b=0; t=0; s=0; bs=0; c=0;
            active_ref=0; done_ref=0; finished=0;
            while(!finished && cycles<180) begin
                @(posedge clk); cycles=cycles+1;
                if($isunknown({dut.Datapath.StallD,dut.fetch_stall,dut.Datapath.FlushE,dut.Datapath.PCSrcD_Valid}))
                    $fatal(1,"Unknown control case=%0d",id);
                if ((dut.Datapath.ForwardA_D !== 2'b00 && dut.Datapath.ForwardA_D !== 2'b01) ||
                    (dut.Datapath.ForwardB_D !== 2'b00 && dut.Datapath.ForwardB_D !== 2'b01))
                    $fatal(1,"Invalid ID forwarding select case=%0d",id);
                if(dut.Datapath.StallD===1'b1) begin
                    if(dut.Datapath.PCPlus4D===32'd0 || dut.fetch_stall!==1'b1 ||
                       dut.Datapath.FlushE!==1'b1 || dut.Datapath.PCSrcD_Valid!==1'b0 || dut.PCSrcE!==1'b0)
                        $fatal(1,"Bad stall/flush/redirect case=%0d",id);
                    d_idx=dut.Datapath.PCD>>2;
                    if(d_idx<0 || d_idx>finish_idx) $fatal(1,"Bad stall PC");
                    obs[d_idx]=obs[d_idx]+1;
                end
                if(dut.PCSrcE===1'b1 && dut.branchD===1'b1 && dut.Datapath.PCPlus4D!=0) begin
                    if(dut.Datapath.StallD!==0 || dut.fetch_stall!==0 || dut.Datapath.FlushE!==1 ||
                       dut.Datapath.FlushD!==1 || dut.Datapath.PCSrcD_Valid!==0)
                        $fatal(1,"EX redirect lost priority case=%0d",id);
                    if(dut.Datapath.RdE==5 && dut.Datapath.Rs1D==5) jump_conflicts=jump_conflicts+1;
                end
                if(dut.BranchResolvedD_mon===1'b1) begin
                    d_idx=dut.Datapath.PCD>>2;
                    if(d_idx<0 || d_idx>finish_idx) $fatal(1,"Bad branch PC");
                    if(!is_b[d_idx] || seen_b[d_idx]!=0 || dut.BranchTakenD_mon!==taken_b[d_idx] ||
                       dut.Datapath.Src1D!==op1[d_idx] || dut.Datapath.Src2D!==op2[d_idx])
                        $fatal(1,"Branch mismatch case=%0d idx=%0d operands=%h/%h expected=%h/%h",id,d_idx,dut.Datapath.Src1D,dut.Datapath.Src2D,op1[d_idx],op2[d_idx]);
                    seen_b[d_idx]=seen_b[d_idx]+1;
                end
                if(dut.mem_writeM===1'b1 && dut.ALUresultM!=32'h10000014) begin
                    stores=stores+1;
                    if(dut.ALUresultM!==32'd0 || dut.WriteDataM!==32'd9) $fatal(1,"Wrong store data/address case=%0d",id);
                end
                pc_w=dut.PCPlus4W_mon;
                if($isunknown(pc_w)) $fatal(1,"Unknown retirement PC");
                idx=-1;
                if(pc_w!=0) begin
                    idx=(pc_w-4)>>2;
                    if(idx!=next_idx || idx<0 || idx>finish_idx) $fatal(1,"Retirement mismatch case=%0d expected idx=%0d actual=%0d",id,next_idx,idx);
                    if(obs[idx]!=es[idx] || {30'd0,dut.StallCyclesW_mon}!==es[idx])
                        $fatal(1,"Stall mismatch case=%0d idx=%0d ID=%0d WB=%0d expected=%0d",id,idx,obs[idx],dut.StallCyclesW_mon,es[idx]);
                    if(is_b[idx] && seen_b[idx]!=1) $fatal(1,"Missing branch resolution");
                    next_idx=nxt[idx];
                    if(idx==finish_idx) finished=1;
                end else if(dut.StallCyclesW_mon!==2'd0) $fatal(1,"Nonzero WB bubble metadata");
                if(dut.perf_start_w!==(idx==START_IDX) || dut.perf_stop_w!==(idx==stop_idx))
                    $fatal(1,"Marker mismatch case=%0d idx=%0d",id,idx);
                if(idx==START_IDX) begin active_ref=1; done_ref=0; n=0;b=0;t=0;s=0;bs=0;c=0; end
                else if(idx==stop_idx) begin active_ref=0; done_ref=1; end
                else if(active_ref && !done_ref) begin
                    c=c+1;
                    if(idx>=0) begin
                        n=n+1; s=s+es[idx];
                        if(is_b[idx]) begin b=b+1; bs=bs+es[idx]; if(taken_b[idx]) t=t+1; end
                    end
                end
                #1; // compare after NBA; posedge RF writes also completed
                if(dut.perf_retired_count!==n || dut.perf_branch_count!==b || dut.perf_taken_count!==t ||
                   dut.perf_stall_count!==s || dut.perf_branch_stall_count!==bs || dut.perf_cycle_count!==c ||
                   dut.perf_active!==active_ref || dut.perf_done!==done_ref)
                    $fatal(1,"Counter mismatch case=%0d cycle=%0d idx=%0d n=%0d/%0d b=%0d/%0d t=%0d/%0d s=%0d/%0d bs=%0d/%0d c=%0d/%0d",id,cycles,idx,dut.perf_retired_count,n,dut.perf_branch_count,b,dut.perf_taken_count,t,dut.perf_stall_count,s,dut.perf_branch_stall_count,bs,dut.perf_cycle_count,c);
            end
            if(!finished || !done_ref || stores!=expect_stores || jump_conflicts!=expect_jump_conflict)
                $fatal(1,"Completion/store/jump conflict mismatch case=%0d done=%b stores=%0d/%0d conflicts=%0d/%0d",id,finished,stores,expect_stores,jump_conflicts,expect_jump_conflict);
            if(n!=oracle_n || b!=oracle_b || t!=oracle_t || s!=oracle_s || bs!=oracle_bs || c!=formula_c)
                $fatal(1,"Final model check case=%0d cycles=%0d expected=%0d n=%0d stall=%0d taken=%0d jumps=%0d",id,c,formula_c,n,s,t,oracle_j);
            for(j=0;j<32;j=j+1) begin
                if(check_reg[j] && dut.Datapath.Register_fileD.register[j]!==reg_value[j])
                    $fatal(1,"RF mismatch case=%0d x%0d actual=%h expected=%h",id,j,dut.Datapath.Register_fileD.register[j],reg_value[j]);
            end
            passed=passed+1;
            $display("[PASS] %02d %-32s retired=%0d branch=%0d taken=%0d stall=%0d branch_stall=%0d cycles=%0d expected=%0d",id,test_name,n,b,t,s,bs,c,formula_c);
        end
    endtask

    integer test_id;
    initial begin
        force dut.clk_cpu = clk;
        force dut.cpu_reset = reset;
        force dut.InstrF = instr_model;
        force dut.ReadDataM = data_model;
        if(dut.PERF_USE_MARKERS!==1'b1) $fatal(1,"Set PERF_USE_MARKERS=1");
        for(test_id=1;test_id<=TESTS;test_id=test_id+1) run_case(test_id);
        $display("========================================");
        $display("CPU C3 INTERACTION / COUNTER SUITE: %0d/%0d PASS",passed,TESTS);
        $display("========================================");
        $finish;
    end
    initial begin #500000; $fatal(1,"Global simulation timeout"); end
endmodule
