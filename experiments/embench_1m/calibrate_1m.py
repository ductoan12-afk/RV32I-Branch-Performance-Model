import re
import csv
import subprocess
from pathlib import Path

TARGET = 1_000_000
LIMIT = 5_000_000

ROOT = Path(__file__).resolve().parents[2]
SPIKE = Path.home() / "riscv-isa-sim/build/spike"
DTB = ROOT / "experiments/marker_smoke/spike_marker.dtb"

BENCHMARKS = """
aha-mont64 crc32 edn huffbench matmult-int
minver nbody nettle-aes nettle-sha256 nsichneu
picojpeg qrduino sglib-combined slre st
statemate ud wikisort
""".split()

pattern = re.compile(
    r"^([ \t]*#define[ \t]+LOCAL_SCALE_FACTOR[ \t]+)(\d+)",
    re.MULTILINE
)

Path("calibration").mkdir(exist_ok=True)

def calibrate(name):

    # Find original scale factor
    matches = []

    for src in Path(f"../embench/src/{name}").glob("*.c"):
        text = src.read_text()
        m = pattern.search(text)

        if m:
            matches.append((src, text, m))

    if len(matches) != 1:
        raise RuntimeError("Invalid scale factor definition")

    src, text, m = matches[0]
    old_scale = int(m.group(2))

    # Set scale factor to 1 in copied source
    dst = Path("src") / name / src.name

    dst.write_text(
        pattern.sub(lambda m: m.group(1) + "1", text)
    )

    # Build using existing verified script
    with open(f"calibration/{name}_build.log", "w") as log:
        subprocess.run(
            ["bash", "build_embench.sh", name],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True
        )

    elf = Path(f"build_spike/{name}/{name}.elf")
    raw = Path(f"calibration/{name}_raw.log")

    # Run one benchmark iteration
    subprocess.run([
        str(SPIKE),
        "--isa=RV32I",
        f"--dtb={DTB}",
        "-m0x10000000:0x1000,0x80000000:0x04000000",
        "--log-commits",
        f"--instructions={LIMIT}",
        f"--log={raw}",
        str(elf)
    ], check=True)

    # Extract MMIO markers and LED result
    result = subprocess.run(
        ["grep", "-nE", "mem 0x100000(14|00) ", str(raw)],
        capture_output=True,
        text=True
    )

    if result.returncode not in (0, 1):
        raise RuntimeError("Cannot read raw trace")

    markers = result.stdout

    Path(f"calibration/{name}_markers.txt").write_text(markers)

    starts = []
    stops = []
    leds = []

    for line in markers.splitlines():

        line_no = int(line.split(":", 1)[0])

        if line.endswith("mem 0x10000014 0x00000001"):
            starts.append(line_no)

        elif line.endswith("mem 0x10000014 0x00000002"):
            stops.append(line_no)

        elif "mem 0x10000000 " in line:
            leds.append((line_no, line.split()[-1]))

    if len(starts) != 1 or len(stops) != 1:
        raise RuntimeError("Missing or invalid START/STOP")

    if stops[0] <= starts[0]:
        raise RuntimeError("Invalid marker order")

    if not leds or leds[-1][1] != "0x000000a5":
        raise RuntimeError("Functional PASS not confirmed")

    if leds[-1][0] <= stops[0]:
        raise RuntimeError("Invalid functional result order")

    symbols = subprocess.check_output(
        ["riscv64-unknown-elf-nm", "-n", str(elf)],
        text=True
    )

    finished = [
        int(line.split()[0], 16)
        for line in symbols.splitlines()
        if len(line.split()) == 3
        and line.split()[2] == "finished"
    ]

    last = subprocess.check_output(
        ["tail", "-n", "1", str(raw)],
        text=True
    ).split()

    if len(finished) != 1 or int(last[3], 16) != finished[0]:
        raise RuntimeError("FINISHED PC not confirmed")

    # Estimate instructions per iteration
    n_one = stops[0] - starts[0] - 1

    if n_one <= 0:
        raise RuntimeError("Invalid ROI size")

    # Select new scale factor
    new_scale = max(1, round(TARGET / n_one))
    estimated = new_scale * n_one

    return old_scale, n_one, new_scale, estimated


with open("calibration/scale_factors.csv", "w", newline="") as f:

    writer = csv.writer(f)

    writer.writerow([
        "Benchmark",
        "OldScale",
        "OneIteration",
        "NewScale",
        "EstimatedRetired",
        "Status"
    ])

    for name in BENCHMARKS:

        print("\n========================================", flush=True)
        print("CALIBRATION:", name, flush=True)
        print("========================================", flush=True)

        try:
            old, n, new, est = calibrate(name)

            status = "PASS" if 800000 <= est <= 1200000 \
                else "OUTSIDE_TARGET"

            writer.writerow([name, old, n, new, est, status])

            print("Old scale     :", old)
            print("One iteration :", n)
            print("New scale     :", new)
            print("Estimated N   :", est)
            print("STATUS        :", status, flush=True)

        except Exception as e:

            writer.writerow([name, "", "", "", "", str(e)])
            print("[NEED INSPECTION]", e, flush=True)

        f.flush()

print("\nCALIBRATION COMPLETE")
