`timescale 1ns / 1ps

module tb_sodor_c_jump;

    logic clock = 0;
    logic reset = 1;

    always #5 clock = ~clock;

    localparam BASE = 32'h00010000;

    logic [31:0] mem [0:2047];

    wire        imem_valid;
    wire [31:0] imem_addr;
    logic [31:0] imem_data;

    wire        dmem_valid;
    wire [31:0] dmem_addr;
    wire [31:0] dmem_wdata;
    wire        dmem_fcn;
    wire [2:0]  dmem_typ;
    logic [31:0] dmem_rdata;

    // =====================================================
    // ORIGINAL SODOR CORE
    // =====================================================

    Core dut (
        .clock(clock),
        .reset(reset),

        .io_imem_req_valid(imem_valid),
        .io_imem_req_bits_addr(imem_addr),
        .io_imem_resp_valid(imem_valid),
        .io_imem_resp_bits_data(imem_data),

        .io_dmem_req_valid(dmem_valid),
        .io_dmem_req_bits_addr(dmem_addr),
        .io_dmem_req_bits_data(dmem_wdata),
        .io_dmem_req_bits_fcn(dmem_fcn),
        .io_dmem_req_bits_typ(dmem_typ),
        .io_dmem_resp_valid(dmem_valid),
        .io_dmem_resp_bits_data(dmem_rdata),

        .io_interrupt_debug(1'b0),
        .io_interrupt_mtip(1'b0),
        .io_interrupt_msip(1'b0),
        .io_interrupt_meip(1'b0),
        .io_hartid(1'b0)
    );

    // =====================================================
    // ASYNCHRONOUS MEMORY READ
    // =====================================================

    always_comb begin
        imem_data = 32'h00000013;

        if ((imem_addr >= BASE) &&
            (imem_addr < BASE + 8192))
            imem_data = mem[(imem_addr - BASE) >> 2];
    end

    always_comb begin
        dmem_rdata = 32'd0;

        if ((dmem_addr >= BASE) &&
            (dmem_addr < BASE + 8192))
            dmem_rdata = mem[(dmem_addr - BASE) >> 2];
    end

    // =====================================================
    // MEMORY WRITE
    // =====================================================

    always @(posedge clock) begin
        if (!reset && dmem_valid) begin

            if (dmem_typ != 3'd3)
                $fatal(1, "Unexpected memory type");

            if ((dmem_addr < BASE) ||
                (dmem_addr >= BASE + 8192) ||
                (dmem_addr[1:0] != 2'b00))
                $fatal(1, "Invalid memory address");

            if (dmem_fcn)
                mem[(dmem_addr - BASE) >> 2]
                    <= dmem_wdata;
        end
    end

    // =====================================================
    // TEST PROGRAM
    // =====================================================

    initial begin

        for (int i = 0; i < 2048; i++)
            mem[i] = 32'h00000013;


        mem[0]  = 32'h000110b7; // lui x1,0x11
        mem[1]  = 32'h008002ef; // jal x5,+8
        mem[2]  = 32'h00000093; // wrong path
        mem[3]  = 32'h00028313; // addi x6,x5,0
        mem[4]  = 32'h00000397; // auipc x7,0
        mem[5]  = 32'h01138393; // addi x7,x7,17
        mem[6]  = 32'h00038467; // jalr x8,0(x7)
        mem[7]  = 32'h00000093; // wrong path
        mem[8]  = 32'h006404b3; // add x9,x8,x6
        mem[9]  = 32'h0060a023; // sw x6,0(x1)
        mem[10] = 32'h0080a223; // sw x8,4(x1)
        mem[11] = 32'h0090a423; // sw x9,8(x1)
        mem[12] = 32'h0000006f; // jal x0,0

        mem[1024] = 32'd0;
        mem[1025] = 32'd0;
        mem[1026] = 32'd0;

        repeat (5) @(negedge clock);
        reset = 0;
    end

    // =====================================================
    // PERFORMANCE MONITOR
    // =====================================================


    always @(posedge clock) begin
        if (!reset && dut._c_io_ctl_dec_br_redirect)
            $fatal(1, "Unexpected ID branch redirect");
    end

    integer cycles       = 0;

    integer retired      = 0;
    integer stalls       = 0;
    integer full_stalls  = 0;
    integer branches     = 0;
    integer taken        = 0;

    always @(posedge clock) begin
        if (!reset) begin

            cycles = cycles + 1;

            if (dut._c_io_ctl_full_stall)
                full_stalls = full_stalls + 1;

            if (dut._c_io_ctl_dec_stall &&
                dut._d_io_dat_dec_valid &&
                !dut._c_io_ctl_dec_kill &&
                !dut._c_io_ctl_full_stall)
                stalls = stalls + 1;

            if (dut.d.exe_reg_valid &&
                !dut._c_io_ctl_full_stall) begin

                $display(
                    "EX: cycle=%0d pc=%08h inst=%08h",
                    cycles,
                    dut.d.exe_reg_pc,
                    dut.d.exe_reg_inst
                );

                if (dut.d.exe_reg_inst[6:0] == 7'h63) begin

                    branches = branches + 1;

                    if (dut._c_io_ctl_exe_pc_sel == 2'd1)
                        taken = taken + 1;
                end
            end

            if (dut.d.wb_reg_valid) begin

                retired = retired + 1;

                $display(
                    "WB: cycle=%0d retired=%0d inst=%08h",
                    cycles,
                    retired,
                    dut.d.wb_reg_inst
                );

                if (dut.d.wb_reg_inst == 32'h0090a423) begin

                    $display("\n===== SODOR C JUMP RESULT =====");
                    $display("Cycles       = %0d", cycles);
                    $display("Retired      = %0d", retired);
                    $display("Branches     = %0d", branches);
                    $display("Taken        = %0d", taken);
                    $display("Stalls       = %0d", stalls);
                    $display("Full stalls  = %0d", full_stalls);
                    $display("Signature 1  = %08h", mem[1024]);
                    $display("Signature 2  = %08h", mem[1025]);

                    $display("Signature 3 = %08h", mem[1026]);

                    if ((mem[1024] == 32'h00010008) &&
                        (mem[1025] == 32'h0001001c) &&
                        (mem[1026] == 32'h00020024) &&
                        (cycles == 18) &&
                        (retired == 10) &&
                        (branches == 0) &&
                        (taken == 0) &&
                        (stalls == 0) &&
                        (full_stalls == 0)) begin

                        $display("SODOR_C_JUMP: PASS");
                        $finish;
                    end
                    else begin
                        $fatal(1, "SODOR_C_JUMP: FAIL");
                    end
                end
            end

            if (cycles >= 100)
                $fatal(1, "TIMEOUT");
        end
    end

endmodule
