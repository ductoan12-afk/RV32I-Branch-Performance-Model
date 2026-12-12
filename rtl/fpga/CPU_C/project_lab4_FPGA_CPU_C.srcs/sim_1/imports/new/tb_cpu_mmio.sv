`timescale 1ns / 1ps

module tb_cpu_mmio;

    //============================================================
    // 1. TESTBENCH SIGNALS
    //============================================================
    integer btest;
    logic [3:0] btn_test;
    logic [15:0] sw_test;
    logic [15:0] expected_test;
    string test_label_loop;

    // VC707 system clock: 200 MHz differential
    // Clock period = 5 ns
    logic clk_p;
    wire  clk_n;

    // Reset active-high
    logic reset;

    // 16 switch va 4 button
    logic [15:0] sw;
    logic [3:0]  btn;

    // 16 LED dau ra
    wire [15:0] led;

    // Dem so bai PASS / FAIL
    integer pass_count;
    integer fail_count;

    // So chu ky CPU toi da cho moi bai test
    parameter integer LED_TIMEOUT_CYCLES = 5000;

    // So chu ky kiem tra LED giu dung gia tri
    parameter integer STABLE_CYCLES = 50;


    //============================================================
    // 2. GENERATE INPUT CLOCK 100 MHz
    //============================================================

    assign clk_n = ~clk_p;

    initial clk_p = 1'b0;
    always #2.5 clk_p = ~clk_p;


    //============================================================
    // 3. INSTANTIATE DUT
    //============================================================

    rv32i_top_mmio_demo dut (
        .clk_p (clk_p),
        .clk_n (clk_n),
        .reset (reset),
        .sw    (sw),
        .btn   (btn),
        .led   (led)
    );


    //============================================================
    // 4. GLOBAL SIMULATION WATCHDOG
    //    Tranh mo phong chay mai neu clock khong hoat dong.
    //============================================================

    initial begin
        #10000000;

        $display("");
        $display("================================================");
        $display("[FAIL] GLOBAL WATCHDOG: simulation timeout");
        $display("Kiem tra clock, locked, reset va CPU.");
        $display("================================================");

        $finish;
    end


    //============================================================
    // 5. WAIT FOR CLOCKING WIZARD AND CPU RESET
    //============================================================

    task automatic wait_for_cpu_ready;
        integer n;

        begin
            $display("");
            $display("[INFO] Waiting for Clocking Wizard LOCKED...");

            // Cho toi da 20000 chu ky clock dau vao.
            // Moi chu ky clock dau vao = 10 ns.
            n = 0;

            while ((dut.clk_locked !== 1'b1) &&
                   (n < 20000)) begin
                @(posedge clk_p);
                n = n + 1;
            end

            if (dut.clk_locked !== 1'b1) begin
                fail_count = fail_count + 1;

                $display(
                    "[FAIL] Clocking Wizard did not lock."
                );

                $display(
                    "[DEBUG] clk_locked=%b",
                    dut.clk_locked
                );

                $display(
                    "SUMMARY: PASS=%0d FAIL=%0d",
                    pass_count, fail_count
                );

                $finish;
            end

            $display("[PASS] Clocking Wizard locked = 1");


            // Cho reset_cpu duoc nha.
            n = 0;

            while ((dut.reset_cpu !== 1'b0) &&
                   (n < 1000)) begin
                #1;
                n = n + 1;
            end

            if (dut.reset_cpu !== 1'b0) begin
                fail_count = fail_count + 1;

                $display(
                    "[FAIL] reset_cpu did not deassert."
                );

                $display(
                    "[DEBUG] reset_cpu=%b",
                    dut.reset_cpu
                );

                $display(
                    "SUMMARY: PASS=%0d FAIL=%0d",
                    pass_count, fail_count
                );

                $finish;
            end

            // Cho CPU them mot vai chu ky de bat dau chay.
            repeat (5) @(negedge dut.clk_cpu);

            $display("[PASS] CPU reset released.");
        end
    endtask


    //============================================================
    // 6. CHECK ACTUAL CPU CLOCK PERIOD
    //============================================================

    task automatic check_clock_period;

        realtime t1;
        realtime t2;
        realtime period_ns;
        realtime freq_mhz;

        begin
            @(posedge dut.clk_cpu);
            t1 = $realtime;

            @(posedge dut.clk_cpu);
            t2 = $realtime;

            period_ns = t2 - t1;
            freq_mhz  = 1000.0 / period_ns;

            $display("");
            $display("--------------- CLOCK TEST ---------------");

            $display(
                "[INFO] clk_cpu period = %0.3f ns",
                period_ns
            );

            $display(
                "[INFO] clk_cpu frequency = %0.3f MHz",
                freq_mhz
            );

            // Chap nhan clock 100 MHz.
            // Chu ky tuong ung la 10 ns.
            if ((period_ns >= 9.5) &&
                (period_ns <= 10.5)) begin

                pass_count = pass_count + 1;

                $display("[PASS] CPU clock period is in range.");

            end
            else begin

                fail_count = fail_count + 1;

                $display(
                    "[FAIL] Unexpected CPU clock period."
                );

                $display(
                    "[INFO] Expected 100 MHz."
                );

            end

            $display("------------------------------------------");
        end
    endtask


    //============================================================
    // 7. CHECK LED EXPECTED VALUE
    //
    //    Cho toi da LED_TIMEOUT_CYCLES chu ky CPU.
    //    Khi LED dat gia tri mong doi, kiem tra no giu dung
    //    gia tri trong STABLE_CYCLES chu ky tiep theo.
    //============================================================

    task automatic check_led;

        input [15:0] expected;
        input string test_name;

        integer waited;
        integer j;
        reg stable_ok;

        begin

            waited = 0;

            // Doi LED dat gia tri mong doi.
            while ((led !== expected) &&
                   (waited < LED_TIMEOUT_CYCLES)) begin

                @(negedge dut.clk_cpu);

                waited = waited + 1;

            end


            // Neu het thoi gian ma LED van sai.
            if (led !== expected) begin

                fail_count = fail_count + 1;

                $display(
                    "[FAIL] %s: expected %04h, got %04h",
                    test_name, expected, led
                );

                $display(
                    "       Timeout after %0d CPU cycles.",
                    waited
                );

            end
            else begin

                // Kiem tra LED tiep tuc giu dung gia tri.
                stable_ok = 1'b1;

                for (j = 0; j < STABLE_CYCLES; j = j + 1) begin

                    @(negedge dut.clk_cpu);

                    if (led !== expected)
                        stable_ok = 1'b0;

                end


                if (stable_ok === 1'b1) begin

                    pass_count = pass_count + 1;

                    $display(
                        "[PASS] %s: LED = %04h, wait=%0d cycles",
                        test_name, expected, waited
                    );

                end
                else begin

                    fail_count = fail_count + 1;

                    $display(
                        "[FAIL] %s: LED did not remain stable.",
                        test_name
                    );

                    $display(
                        "       Expected = %04h, Actual = %04h",
                        expected, led
                    );

                end

            end

        end
    endtask


    //============================================================
    // 8. MAIN TEST SEQUENCE
    //============================================================

    initial begin

        // Khoi tao bo dem.
        pass_count = 0;
        fail_count = 0;

        // Clock duoc tao o khoi always.
        reset = 1'b1;
        sw    = 16'hA55A;
        btn   = 4'b0000;


        $display("");
        $display("================================================");
        $display("       RV32I CPU MMIO ROBUST TEST");
        $display("================================================");

        $display("[INFO] Input clock = 100 MHz");
        $display("[INFO] CPU clock expected = 75/80 MHz");


        // Giu reset 200 ns.
        repeat (40) @(posedge clk_p);
        @(negedge clk_p);

        reset = 1'b0;


        // Doi Clocking Wizard khoa clock va reset_cpu duoc nha.
        wait_for_cpu_ready();


        //========================================================
        // TEST 1: CPU CLOCK
        //========================================================

        check_clock_period();


        //========================================================
        // TEST 2-16: SWITCH PATTERNS
        // Button = 0, LED phai hien thi gia tri switch.
        //========================================================

        $display("");
        $display("========== SWITCH TESTS ==========");

        btn = 4'b0000;

        sw = 16'hA55A;
        check_led(16'hA55A, "Switch A55A");

        sw = 16'h0000;
        check_led(16'h0000, "Switch 0000");

        sw = 16'hFFFF;
        check_led(16'hFFFF, "Switch FFFF");

        sw = 16'h0001;
        check_led(16'h0001, "Switch 0001");

        sw = 16'h8000;
        check_led(16'h8000, "Switch 8000");

        sw = 16'h5555;
        check_led(16'h5555, "Switch 5555");

        sw = 16'hAAAA;
        check_led(16'hAAAA, "Switch AAAA");

        sw = 16'h0F0F;
        check_led(16'h0F0F, "Switch 0F0F");

        sw = 16'hF0F0;
        check_led(16'hF0F0, "Switch F0F0");

        sw = 16'h1234;
        check_led(16'h1234, "Switch 1234");

        sw = 16'h0BAD;
        check_led(16'h0BAD, "Switch 0BAD");

        sw = 16'h7FFF;
        check_led(16'h7FFF, "Switch 7FFF");

        sw = 16'h00FF;
        check_led(16'h00FF, "Switch 00FF");

        sw = 16'hFF00;
        check_led(16'hFF00, "Switch FF00");

        sw = 16'h3C69;
        check_led(16'h3C69, "Switch 3C69");


        //========================================================
        // TEST 17-24: BUTTON PATTERNS
        // Button khac 0, LED phai hien thi gia tri button.
        //========================================================

        //============================================================
        // EXHAUSTIVE BUTTON TEST: ALL 16 COMBINATIONS
        //
        // Firmware behavior from the .coe:
        //   btn[0] == 1 -> LED displays btn[3:0]
        //   btn[0] == 0 -> LED displays switch[15:0]
        //
        // A different switch value is used for each pattern so that
        // a stale LED value cannot immediately pass the next test.
        //============================================================
        
        $display("");
        $display("========== ALL 16 BUTTON COMBINATIONS ==========");
        
        for (btest = 0; btest < 16; btest = btest + 1) begin
        
            btn_test = btest[3:0];
        
            // Unique switch value for this test case.
            sw_test = 16'hA000 | {12'h000, btn_test};
        
            // Apply inputs.
            sw  = sw_test;
            btn = btn_test;
        
            // Expected result is derived from the decoded firmware.
            if (btn_test[0] == 1'b1) begin
                expected_test = {12'h000, btn_test};
        
                test_label_loop =
                    $sformatf("BTN=%04b: button mode", btn_test);
            end
            else begin
                expected_test = sw_test;
        
                test_label_loop =
                    $sformatf("BTN=%04b: switch mode", btn_test);
            end
        
            $display(
                "[INFO] BTN=%04b SW=%04h expected LED=%04h",
                btn_test, sw_test, expected_test
            );
        
            check_led(expected_test, test_label_loop);
        
        end

        //========================================================
        // TEST 25: RELEASE BUTTON, RESTORE SWITCH DISPLAY
        //========================================================

        $display("");
        $display("========== SWITCH RESTORE TEST ==========");

        sw  = 16'hA55A;
        btn = 4'b0000;

        check_led(
            16'hA55A,
            "Release buttons, restore switch A55A"
        );


        //========================================================
        // TEST 26: RESET DURING OPERATION
        //========================================================

        $display("");
        $display("========== RESET RECOVERY TEST ==========");

        // Chon gia tri moi de xac dinh CPU da khoi dong lai.
        sw  = 16'h6996;
        btn = 4'b0000;

        // Cho 1 ns, sau do kich hoat reset.
        #1;
        reset = 1'b1;

        // Reset 200 ns bang clock dau vao 100 MHz.
        repeat (40) @(posedge clk_p);
        @(negedge clk_p);   

        reset = 1'b0;

        // Clocking Wizard co the can khoa clock lai.
        wait_for_cpu_ready();

        // CPU phai chay lai chuong trinh va hien thi switch moi.
        check_led(
            16'h6996,
            "CPU recovers after reset"
        );


        //========================================================
        // 9. FINAL SUMMARY
        //========================================================

        $display("");
        $display("================================================");
        $display("       ROBUST TEST SUMMARY");
        $display("================================================");

        $display("TOTAL PASS = %0d", pass_count);
        $display("TOTAL FAIL = %0d", fail_count);

        if (fail_count == 0) begin

            $display("");
            $display("[OVERALL PASS] ALL TESTS PASSED.");

        end
        else begin

            $display("");
            $display("[OVERALL FAIL] SOME TESTS FAILED.");

        end

        $display("================================================");

        $finish;

    end

endmodule