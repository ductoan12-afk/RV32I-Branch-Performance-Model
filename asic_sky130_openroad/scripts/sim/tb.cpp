#include "Vsim_top.h"
#include "verilated.h"
#if VM_COVERAGE
#include "verilated_cov.h"
#endif
#include <cstdio>
#include <cstdlib>
// usage: simv <max_cycles> [roi_window]  -- with coverage, toggles are counted over the first roi_window ROI cycles
int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vsim_top* t = new Vsim_top;
    unsigned long long maxc = argc > 1 ? strtoull(argv[1], 0, 10) : 40000000ULL;
    unsigned long long win = argc > 2 ? strtoull(argv[2], 0, 10) : 0ULL;
    t->clk = 0; t->rst = 1;
    for (int i = 0; i < 10; i++) { t->clk = 1; t->eval(); t->clk = 0; t->eval(); }
    t->rst = 0;
    bool was_active = false, written = false; unsigned long long c = 0, roi_start = 0;
    for (c = 0; c < maxc; c++) {
        t->clk = 1; t->eval(); t->clk = 0; t->eval();
        if (t->roi_active && !was_active) {
#if VM_COVERAGE
            VerilatedCov::zero();
#endif
            roi_start = c; was_active = true;
        }
        if (was_active && !written && win && (c - roi_start) == win) {
#if VM_COVERAGE
            VerilatedCov::write("coverage.dat");
#endif
            written = true;
            printf("WINDOW %llu\n", win); fflush(stdout);
            break;
        }
        if (t->roi_done) break;
    }
    printf("ROI_CYCLES %u DONE %d SIMCYC %llu ROI_START %llu\n", t->roi_cycles, (int)t->roi_done, c, roi_start);
#if VM_COVERAGE
    if (!written) VerilatedCov::write("coverage.dat");
#endif
    t->final(); delete t; return 0;
}
