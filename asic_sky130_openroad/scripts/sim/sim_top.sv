// Gate-level CoreMark testbench: post-route cpu_core netlist + behavioral SRAMs + RTL data memory/MMIO of the FPGA SoC.
module sim_top (input logic clk, input logic rst,
                output logic roi_active, output logic roi_done, output logic [31:0] roi_cycles);
    logic [31:0] InstrF, ReadDataM, PCF, PCNextF, ALUresultM, WriteDataM, ALUResultE;
    logic StallF, mem_writeM;
    logic [2:0] funct3E, funct3M;
    logic [15:0] led; logic uart_tx;

    cpu_core dut (.clk(clk), .reset(rst), .InstrF(InstrF), .ReadDataM(ReadDataM), .PCF(PCF), .PCNextF(PCNextF),
                  .StallF(StallF), .ALUresultM(ALUresultM), .WriteDataM(WriteDataM), .mem_writeM(mem_writeM),
`ifdef HAS_FLAGS
                  .ZeroE(), .LessE(), .branchE(),
`endif
                  .ALUResultE(ALUResultE), .funct3E(funct3E), .funct3M(funct3M));

    // Instruction BRAM: 8192 x 32, read latency 1, enable = !StallF (Port A); CPU stores mirror into it (Port B).
    logic [31:0] imem [0:8191];
    initial begin
        for (int i = 0; i < 8192; i++) imem[i] = 32'd0;
        $readmemh("coremark.hex", imem);
    end
    always_ff @(posedge clk) if (!StallF) InstrF <= imem[PCF[14:2]];
    always_ff @(posedge clk) begin
        if (mem_writeM && (ALUresultM[31:15] == 17'd0)) begin
            case (funct3M)
                3'b000: case (ALUresultM[1:0])
                    2'b00: imem[ALUresultM[14:2]][7:0]   <= WriteDataM[7:0];
                    2'b01: imem[ALUresultM[14:2]][15:8]  <= WriteDataM[7:0];
                    2'b10: imem[ALUresultM[14:2]][23:16] <= WriteDataM[7:0];
                    2'b11: imem[ALUresultM[14:2]][31:24] <= WriteDataM[7:0];
                endcase
                3'b001: if (ALUresultM[1]) imem[ALUresultM[14:2]][31:16] <= WriteDataM[15:0];
                        else               imem[ALUresultM[14:2]][15:0]  <= WriteDataM[15:0];
                default: imem[ALUresultM[14:2]] <= WriteDataM;
            endcase
        end
    end

    Data_memory_mmio_fpga dmem (.clk(clk), .reset(rst), .we(mem_writeM), .A(ALUresultM), .wd(WriteDataM), .funct3(funct3M),
                                .A_read(ALUResultE), .funct3_read(funct3E), .loader_we(1'b0), .loader_addr(13'd0),
                                .loader_data(32'd0), .RD(ReadDataM), .sw(16'd0), .btn(5'd0), .led(led), .uart_tx(uart_tx));

    // CoreMark START/STOP markers, aligned to WB as in the SoC performance counter.
    localparam logic [31:0] PERF_CTRL_ADDR = 32'h1000_0014;
    logic start_m, stop_m, start_w, stop_w;
    assign start_m = mem_writeM && (ALUresultM == PERF_CTRL_ADDR) && (funct3M == 3'b010) && (WriteDataM == 32'd1);
    assign stop_m  = mem_writeM && (ALUresultM == PERF_CTRL_ADDR) && (funct3M == 3'b010) && (WriteDataM == 32'd2);
    always_ff @(posedge clk) begin
        if (rst) begin start_w <= 0; stop_w <= 0; roi_active <= 0; roi_done <= 0; roi_cycles <= 0; end
        else begin
            start_w <= start_m; stop_w <= stop_m;
            if (start_w) begin roi_cycles <= 0; roi_active <= 1; roi_done <= 0; end
            else if (stop_w) begin roi_active <= 0; roi_done <= 1; end
            else if (roi_active && !roi_done) roi_cycles <= roi_cycles + 1;
        end
    end
endmodule
