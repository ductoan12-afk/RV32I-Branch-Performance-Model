import csv
import sys

spike_path = sys.argv[1]
rtl_path = sys.argv[2]

MARKERS = {
    "0": "NONE",
    "1": "START",
    "2": "STOP"
}

total = 0
roi_retired = 0
branches = 0
taken = 0
active = False
start_seen = False
stop_seen = False

with open(spike_path) as sf, open(rtl_path) as rf:

    spike = csv.DictReader(sf)
    rtl = csv.DictReader(rf)

    for s in spike:

        r = next(rtl, None)

        if r is None:
            raise SystemExit("FAIL: RTL trace ended early")

        total += 1

        s_pc = int(s["pc"], 16)
        r_pc = int(r["pc"], 16)

        s_inst = int(s["instr"], 16)
        r_inst = int(r["instr"], 16)

        s_taken = int(s["taken"] or "0")
        r_taken = int(r["taken"])

        s_marker = s["marker"]
        r_marker = MARKERS[r["marker"]]

        expected = (
            s_pc, s_inst, s_taken, s_marker
        )

        measured = (
            r_pc, r_inst, r_taken, r_marker
        )

        if expected != measured:
            print(f"FAIL at instruction {total}")
            print("SPIKE:", s)
            print("RTL:  ", r)
            raise SystemExit(1)

        if s_marker == "START":

            if start_seen:
                raise SystemExit("FAIL: Duplicate START")

            start_seen = True
            active = True

        elif s_marker == "STOP":

            if not active:
                raise SystemExit("FAIL: STOP without START")

            stop_seen = True
            active = False
            break

        elif active:

            roi_retired += 1

            if (s_inst & 0x7f) == 0x63:
                branches += 1
                taken += s_taken

    if next(rtl, None) is not None:
        raise SystemExit("FAIL: Extra RTL instructions")

if not start_seen or not stop_seen:
    raise SystemExit("FAIL: Missing markers")

print("===== TRACE COMPARISON =====")
print("Matched instructions =", total)
print("ROI retired          =", roi_retired)
print("ROI branches         =", branches)
print("ROI taken            =", taken)
print("PC mismatches        = 0")
print("Instruction mismatch = 0")
print("Outcome mismatches   = 0")
print("Marker mismatches    = 0")
print("TRACE COMPARISON: PASS")
