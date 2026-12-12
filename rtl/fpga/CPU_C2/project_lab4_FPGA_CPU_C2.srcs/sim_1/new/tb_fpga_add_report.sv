`timescale 1ns / 1ps

module tb_fpga_add_report;

    logic sysclk_p = 1'b0;
    wire  sysclk_n;

    logic cpu_reset = 1'b1;

    logic [7:0] gpio_dip_sw = 8'h00;
    logic gpio_btn_n = 1'b0;
    logic gpio_btn_e = 1'b0;
    logic gpio_btn_s = 1'b0;
    logic gpio_btn_w = 1'b0;

    wire [7:0] gpio_led;
    wire uart_tx;

    assign sysclk_n = ~sysclk_p;

    // VC707 differential input clock: 200 MHz
    always #2.5 sysclk_p = ~sysclk_p;

    rv32i_top_mmio_demo_vc707 dut (
        .sysclk_p    (sysclk_p),
        .sysclk_n    (sysclk_n),
        .cpu_reset   (cpu_reset),
        .gpio_dip_sw (gpio_dip_sw),
        .gpio_btn_n  (gpio_btn_n),
        .gpio_btn_e  (gpio_btn_e),
        .gpio_btn_s  (gpio_btn_s),
        .gpio_btn_w  (gpio_btn_w),
        .gpio_led    (gpio_led),
        .uart_tx     (uart_tx)
    );

    initial begin
        $display("========================================");
        $display(" FPGA ADAPTED TEST: rv32ui-p-add");
        $display("========================================");

        // Allow clocking/IP reset sequence to start.
        #200;
        cpu_reset = 1'b0;

        $display("[INFO] CPU reset released; waiting for result LED...");

        fork
            begin : wait_pass
                wait (gpio_led === 8'hA5);
                $display("[PASS] LED = 0x%02X", gpio_led);
                $finish;
            end

            begin : wait_fail
                wait (gpio_led === 8'hF0);
                $display("[FAIL] LED = 0x%02X", gpio_led);
                $finish;
            end

            begin : wait_timeout
                #1000000;
                $display("[TIMEOUT] No PASS/FAIL result was reported.");
                $display(
                    "[DEBUG] LED=%02h locked=%b PCF=%08h InstrF=%08h InstrD=%08h",
                    gpio_led,
                    dut.u_cpu_demo.clk_locked,
                    dut.u_cpu_demo.PCF,
                    dut.u_cpu_demo.InstrF,
                    dut.u_cpu_demo.InstrD
                );
                $finish;
            end
        join_any

        disable fork;
    end

endmodule