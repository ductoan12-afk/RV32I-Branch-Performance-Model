`timescale 1ns / 1ps

// RF4: rising-edge write, asynchronous reads, no internal WB bypass.
// Original logic supplied and experiment usage confirmed by Duc Toan Nguyen.
// Comments and whitespace normalized for distribution.
module Register_file(
    input logic clk,
    input logic we3,
    input logic [4:0] a1, a2, a3,
    input logic [31:0] wd3,
    output logic [31:0] rd1, rd2
);

    logic [31:0] register [31:0];

    initial begin
        integer i;
        for (i = 0; i < 32; i = i + 1) begin
            register[i] = 32'd0;
        end
    end

    always_ff @(posedge clk) begin
        if (we3 && (a3 != 5'd0)) begin
            register[a3] <= wd3;
        end
    end

    assign rd1 = (a1 == 5'd0) ? 32'd0 : register[a1];
    assign rd2 = (a2 == 5'd0) ? 32'd0 : register[a2];

endmodule
