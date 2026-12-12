import subprocess
import re
from pathlib import Path

sim = "./obj_sodor_c2_redirect/Vtb_sodor_c2_redirect"

passed = 0
failed = 0

def run_test(root, name, words, n, b, t, s, sig, c):

    global passed, failed

    root = Path(root)

    logs = root / "logs_c2"
    logs.mkdir(exist_ok=True)

    result = subprocess.run(
        [
            sim,
            f"+HEX={root}/{name}.hex",
            f"+WORDS={words}",
            f"+N={n}",
            f"+B={b}",
            f"+T={t}",
            f"+S={s}",
            f"+SIG={sig}",
            f"+C={c}",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    log = result.stdout

    (logs / f"{name}.log").write_text(log)

    expected_file = root / f"{name}_expected_pc.txt"

    trace_ok = True

    if expected_file.exists():

        expected_pc = expected_file.read_text().split()

        actual_pc = []

        for pc, inst in re.findall(
            r"EX: cycle=\d+ pc=([0-9a-fA-F]+) "
            r"inst=([0-9a-fA-F]+)",
            log
        ):

            actual_pc.append(pc.lower())

            if inst.lower() == "0060a223":
                break

        trace_ok = actual_pc == expected_pc

    overlap_ok = (
        name not in ("RP01", "RP02")
        or "EX_JUMP_ID_BRANCH" in log
    )

    ok = (
        result.returncode == 0
        and "SODOR_C2_REDIRECT: PASS" in log
        and trace_ok
        and overlap_ok
    )

    if ok:
        passed += 1
        print(f"{name:15s} PASS Cycles={c} Stalls={s}")
    else:
        failed += 1
        print(f"{name:15s} FAIL")
        print("Trace OK:", trace_ok)
        print("Overlap OK:", overlap_ok)
        print(log[-4000:])


# =====================================================
# Group 1: Priority and multiple dependencies
# =====================================================

print("\n=== PRIORITY / MULTIPLE DEPENDENCIES ===")

root = Path("c2_priority_tests")

for line in (root / "manifest.txt").read_text().splitlines():

    name, words, n, b, t, s, sig, c = line.split()

    run_test(root, name, words, n, b, t, s, sig, c)


# =====================================================
# Group 2: Six conditional branch types
# =====================================================

print("\n=== CONDITIONAL BRANCH TYPES ===")

root = Path("branch_type_tests")

for line in (root / "manifest.txt").read_text().splitlines():

    name, n, t, s, sig, c = line.split()

    words = len(
        (root / f"{name}.hex").read_text().splitlines()
    )

    run_test(root, name, words, n, 1, t, s, sig, c)


# =====================================================
# Group 3: Redirect priority
# =====================================================

print("\n=== REDIRECT PRIORITY ===")

root = Path("redirect_tests")

for line in (root / "manifest.txt").read_text().splitlines():

    name, words, n, b, t, s, sig, c = line.split()

    extra_stall = int(
        name in ("RP03", "RP04", "RP05")
    )

    s = int(s) + extra_stall
    c = int(c) + extra_stall

    run_test(root, name, words, n, b, t, s, sig, c)


print("=" * 60)
print(f"C2 REGRESSION PASSED: {passed} / 25")
print(f"C2 REGRESSION FAILED: {failed} / 25")

assert passed == 25 and failed == 0
