#!/usr/bin/env python3
"""Check the public research artifact without modifying archived results."""
import csv
import hashlib
import gzip
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label, *args, cwd=ROOT):
    print(f"\n== {label} ==", flush=True)
    subprocess.run([sys.executable, "-E", "-B", *args], cwd=cwd, check=True)


def verify_manifest():
    print("\n== Supplementary SHA-256 manifest ==", flush=True)
    entries = (ROOT / "supplementary_evidence.sha256").read_text(
        encoding="utf-8").splitlines()
    for line in entries:
        expected, name = line.split("  ", 1)
        path = ROOT / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Hash mismatch: {name}")
    print(f"PASS: {len(entries)} supplementary files.", flush=True)


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def verify_placement():
    inputs = [
        "fpga_multiseed/verify.py",
        "fpga_multiseed/FPGA_multiseed.zip",
        "experiments/coremark/results/coremark_iter10_results.csv",
        "experiments/embench_1m/results/cpu_a_measured.csv",
        "evidence/paper/Embench_FPGA_validation.csv",
    ]
    with tempfile.TemporaryDirectory(prefix="rv32i-evidence-") as tmp:
        dest = Path(tmp)
        for name in inputs:
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        run("FPGA placement reports", "fpga_multiseed/verify.py", cwd=dest)
        for name in ("results.csv", "summary.csv"):
            rel = "fpga_multiseed/" + name
            if read_csv(dest / rel) != read_csv(ROOT / rel):
                raise ValueError(f"Regenerated table differs: {rel}")
    print("PASS: regenerated placement tables match archived values.", flush=True)


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or later is required.")
    verify_manifest()
    run("RF1 project layout", "tools/verify_rtl_layout.py")
    run("Model unit tests", "-m", "unittest", "discover", "-s", "models", "-p", "test_*.py")
    run("UART packet unit tests", "-m", "unittest", "discover", "-s", "tools/tests", "-p", "test_*.py")
    run("FPGA captures, RF1 reports, model tables and source hashes", "evidence/paper/verify.py")
    run("Manuscript results and small-trace replay", "tools/verify_paper_results.py")
    verify_placement()
    run("Runtime counter consistency", "runtime/verify.py")
    run("SKY130 global-routing archive", "asic_sky130_openroad/verify.py")
    directory = ROOT / "asic_sky130/netlists"
    for line in (directory / "SHA256SUMS.uncompressed").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        with gzip.open(directory / (name.strip() + ".gz"), "rb") as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        if actual != digest:
            raise ValueError(f"Uncompressed ASIC netlist mismatch: {name}")
    print("PASS: five uncompressed pre-layout netlist hashes.")
    print("\nPASS: all archive verification checks completed. No hardware runs were executed.")


if __name__ == "__main__":
    main()
