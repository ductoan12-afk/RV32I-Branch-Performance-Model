`timescale 1ns / 1ps

module tb_sodor_c2_benchmark;

    logic clock = 0;
    logic reset = 1;

    always #5 clock = ~clock;

    localparam logic [31:0] BASE = 32'h80000000;
    localparam logic [31:0] LIMIT = 32'h80010000;

    localparam logic [31:0] UART_DATA   = 32'h1000000c;
    localparam logic [31:0] UART_STATUS = 32'h10000010;
    localparam logic [31:0] PERF_CTRL   = 32'h10000014;

    logic [31:0] mem [0:16383];

    wire imem_valid;
    wire [31:0] imem_addr;
    logic [31:0] imem_data;

    wire dmem_valid;
    wire [31:0] dmem_addr;
    wire [31:0] dmem_wdata;
    wire dmem_fcn;
    wire [2:0] dmem_typ;
    logic [31:0] dmem_rdata;

    logic [31:0] shifted_data;

    string hex_file;
    string trace_file;
    string uart_text = "";

    integer trace_fd;
    integer timeout_cycles = 20000000;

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
    // INSTRUCTION MEMORY + BOOT TRAMPOLINE
    // =====================================================

    always_comb begin

        imem_data = 32'h00000013;

        case (imem_addr)

            32'h00010000:
                imem_data = 32'h800002b7;

            32'h00010004:
                imem_data = 32'h00028067;

            default: begin
                if (imem_addr >= BASE &&
                    imem_addr < LIMIT)
                    imem_data =
                        mem[(imem_addr - BASE) >> 2];
            end

        endcase
    end

    // =====================================================
    // DATA MEMORY - ASYNCHRONOUS READ
    // =====================================================

    always_comb begin

        shifted_data = 32'd0;
        dmem_rdata = 32'd0;

        if (dmem_addr >= BASE &&
            dmem_addr < LIMIT) begin

            shifted_data =
                mem[(dmem_addr - BASE) >> 2]
                >> (8 * dmem_addr[1:0]);

            case (dmem_typ)

                3'd1: // LB
                    dmem_rdata = {
                        {24{shifted_data[7]}},
                        shifted_data[7:0]
                    };

                3'd2: // LH
                    dmem_rdata = {
                        {16{shifted_data[15]}},
                        shifted_data[15:0]
                    };

                3'd3: // LW
                    dmem_rdata = shifted_data;

                3'd5: // LBU
                    dmem_rdata = {
                        24'd0, shifted_data[7:0]
                    };

                3'd6: // LHU
                    dmem_rdata = {
                        16'd0, shifted_data[15:0]
                    };

                3'd7: // WU
                    dmem_rdata = shifted_data;

                default:
                    dmem_rdata = 32'd0;

            endcase

        end
        else if (dmem_addr == UART_STATUS)
            dmem_rdata = 32'd1;

    end

    // =====================================================
    // PERFORMANCE MONITOR STATE
    // =====================================================

    integer cycles = 0;
    integer start_cycle = 0;

    integer perf_cycle_count = 0;
    integer perf_retired_count = 0;
    integer perf_branch_count = 0;
    integer perf_taken_count = 0;
    integer perf_stall_count = 0;
    integer perf_branch_stall_count = 0;
    integer perf_stop_stall = 0;

    logic perf_active = 0;
    logic perf_done = 0;

    integer pending_stalls = 0;
    integer stalls_e = 0;
    integer stalls_m = 0;
    integer stalls_w = 0;

    logic taken_e = 0;
    logic taken_m = 0;
    logic taken_w = 0;

    logic [31:0] pc_w = 0;

    // 0 = normal instruction
    // 1 = START marker
    // 2 = STOP marker

    logic [1:0] marker_w = 0;

    logic trace_started = 0;

    wire wb_branch =
        dut.d.wb_reg_inst[6:0] == 7'h63;

    // =====================================================
    // MEMORY WRITE AND MMIO
    // =====================================================

    always @(posedge clock) begin

        if (!reset && dmem_valid) begin

            if (dmem_addr >= BASE &&
                dmem_addr < LIMIT) begin

                if ((dmem_typ == 3'd2 ||
                     dmem_typ == 3'd6) &&
                     dmem_addr[0])
                    $fatal(1, "Misaligned halfword");

                if ((dmem_typ == 3'd3 ||
                     dmem_typ == 3'd7) &&
                     dmem_addr[1:0] != 0)
                    $fatal(1, "Misaligned word");

                if (dmem_fcn) begin

                    case (dmem_typ)

                        3'd1:
                            mem[(dmem_addr-BASE)>>2]
                                [8*dmem_addr[1:0] +: 8]
                                    <= dmem_wdata[7:0];

                        3'd2:
                            mem[(dmem_addr-BASE)>>2]
                                [8*dmem_addr[1:0] +: 16]
                                    <= dmem_wdata[15:0];

                        3'd3:
                            mem[(dmem_addr-BASE)>>2]
                                    <= dmem_wdata;

                        default:
                            $fatal(1, "Unsupported store type");

                    endcase
                end

            end
            else if (dmem_addr == 32'h10000000 &&
                     dmem_fcn &&
                     dmem_typ == 3'd3) begin

                $display("REPORT MMIO: %08h", dmem_wdata);

                if (!perf_done)
                    $fatal(1, "Report before STOP marker");

                if (dmem_wdata == 32'h000000a5)
                    $display("REPORT SIGNATURE: PASS");

                else
                    $fatal(1, "Invalid or failed benchmark signature");

            end
            else if (dmem_addr == UART_DATA &&
                     dmem_fcn) begin

                uart_text = {
                    uart_text,
                    $sformatf("%c", dmem_wdata[7:0])
                };

                if (dmem_wdata[7:0] == 8'h0a) begin

                    $display("%s", uart_text);

                    if (!perf_done)
                        $fatal(1, "Missing STOP marker");

                    if (uart_text == "EMBENCH: PASS\r\n" ||
                        uart_text == "EMBENCH: PASS\n") begin

                        $display("SODOR_BENCHMARK: PASS");
                        $finish;

                    end
                    else
                        $fatal(1, "Benchmark verification failed");
                end

            end
            else if (dmem_addr == UART_STATUS) begin
                // UART always ready.
            end
            else if (dmem_addr == PERF_CTRL &&
                     dmem_fcn &&
                     dmem_typ == 3'd3 &&
                     (dmem_wdata == 1 || dmem_wdata == 2)) begin
                // Marker handled by performance monitor.
            end
            else begin

                $fatal(
                    1,
                    "Unexpected memory address: %08h",
                    dmem_addr
                );

            end

        end

    end

    // =====================================================
    // STALL AND BRANCH METADATA ALIGNMENT
    // =====================================================

    always @(posedge clock) begin

        if (reset) begin

            pending_stalls <= 0;
            stalls_e <= 0;
            stalls_m <= 0;
            stalls_w <= 0;

            taken_e <= 0;
            taken_m <= 0;
            taken_w <= 0;
            pc_w <= 0;
            marker_w <= 0;

        end
        else begin

            if (dut._c_io_ctl_full_stall)
                $fatal(1, "Unexpected full pipeline stall");

            if (dut._c_io_ctl_pipeline_kill)
                $fatal(1, "Unexpected exception or interrupt");

            // Count stalls belonging to the instruction in ID.

            if (dut._c_io_ctl_dec_kill ||
                !dut._d_io_dat_dec_valid) begin

                pending_stalls <= 0;
                stalls_e <= 0;

            end
            else if (dut._c_io_ctl_dec_stall) begin

                pending_stalls <= pending_stalls + 1;
                stalls_e <= 0;

            end
            else begin

                stalls_e <= pending_stalls;
                pending_stalls <= 0;

            end

            stalls_m <= stalls_e;
            stalls_w <= stalls_m;

            // SODOR_C2: observe actual ID branch redirect.
            taken_e <= dut._c_io_ctl_dec_br_redirect;

            taken_m <= dut.d.exe_reg_valid &&
                       dut.d.exe_reg_inst[6:0] == 7'h63 &&
                       taken_e;

            // Check validity of early redirect.
            if (dut._c_io_ctl_dec_br_redirect) begin

                if (!dut._d_io_dat_dec_valid ||
                    dut._c_io_ctl_dec_stall ||
                    dut._c_io_ctl_full_stall ||
                    dut._c_io_ctl_dec_kill)

                    $fatal(1, "Invalid ID branch redirect");

                if (dut._d_io_dat_dec_inst[6:0] != 7'h63)

                    $fatal(1, "Non-branch ID redirect");

            end

            // All aligned conditional branches must
            // resolve at ID, never redirect again at EX.
            if (dut.d.exe_reg_valid &&
                dut.d.exe_reg_inst[6:0] == 7'h63 &&
                dut._c_io_ctl_exe_pc_sel == 2'd1)

                $fatal(1, "Unexpected EX branch redirect");

            taken_w <= taken_m;

            pc_w <= dut.d.mem_reg_pc;

            marker_w <= 0;

            if (dut.d.mem_reg_valid &&
                dmem_valid &&
                dmem_fcn &&
                dmem_addr == PERF_CTRL &&
                dmem_typ == 3'd3) begin

                if (dmem_wdata == 1)
                    marker_w <= 1;

                if (dmem_wdata == 2)
                    marker_w <= 2;

            end

        end

    end

    // =====================================================
    // RETIREMENT AND PERFORMANCE COUNTERS
    // =====================================================

    always @(posedge clock) begin

        if (!reset) begin

            cycles = cycles + 1;

            if (dut.d.wb_reg_valid) begin

                if (pc_w == BASE)
                    trace_started = 1;

                if (trace_started && !perf_done) begin

                    $fdisplay(
                        trace_fd,
                        "%08h,%08h,%0d,%0d,%0d,%0d",
                        pc_w,
                        dut.d.wb_reg_inst,
                        wb_branch && taken_w,
                        marker_w,
                        cycles,
                        stalls_w
                    );

                end

                if (marker_w == 1) begin

                    if (perf_active || perf_done)
                        $fatal(1, "Unexpected START");

                    perf_active = 1;
                    start_cycle = cycles;

                    $display("START: cycle=%0d", cycles);

                end
                else if (marker_w == 2) begin

                    if (!perf_active)
                        $fatal(1, "STOP without START");

                    perf_active = 0;
                    perf_done = 1;

                    perf_cycle_count =
                        cycles - start_cycle - 1;

                    perf_stop_stall = stalls_w;

                    $display("\n===== SODOR RESULT =====");

                    $display("Cycles       = %0d",
                        perf_cycle_count);

                    $display("Retired      = %0d",
                        perf_retired_count);

                    $display("Branches     = %0d",
                        perf_branch_count);

                    $display("Taken        = %0d",
                        perf_taken_count);

                    $display("Total stall  = %0d",
                        perf_stall_count);

                    $display("Branch stall = %0d",
                        perf_branch_stall_count);

                    $display("STOP stall   = %0d",
                        perf_stop_stall);

                    $display("Full stall   = 0");

                    $fclose(trace_fd);

                end
                else if (perf_active) begin

                    perf_retired_count =
                        perf_retired_count + 1;

                    perf_stall_count =
                        perf_stall_count + stalls_w;

                    if (wb_branch) begin

                        perf_branch_count =
                            perf_branch_count + 1;

                        perf_branch_stall_count =
                            perf_branch_stall_count +
                            stalls_w;

                        if (taken_w)
                            perf_taken_count =
                                perf_taken_count + 1;

                    end

                end

            end

            if (cycles >= timeout_cycles)
                $fatal(1, "Simulation timeout");

        end

    end

    // =====================================================
    // INITIALIZATION
    // =====================================================

    initial begin

        if (!$value$plusargs("HEX=%s", hex_file))
            $fatal(1, "Missing HEX file");

        if (!$value$plusargs("TRACE=%s", trace_file))
            $fatal(1, "Missing TRACE file");

        void'($value$plusargs(
            "TIMEOUT=%d", timeout_cycles
        ));

        $readmemh(hex_file, mem);

        trace_fd = $fopen(trace_file, "w");

        if (trace_fd == 0)
            $fatal(1, "Cannot open trace file");

        $fdisplay(
            trace_fd,
            "pc,instr,taken,marker,cycle,stalls"
        );

        repeat (5) @(negedge clock);

        reset = 0;

    end

endmodule
