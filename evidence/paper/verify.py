"""Verify archived paper evidence. Run with Python 3 from any directory."""
import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def check_capture(stem, expected, rf4=False):
    records = rows(HERE / (stem + ".csv"))
    archive = HERE / (stem + ".zip")
    assert len(records) == expected
    assert len({(r["cpu"], r.get("benchmark", "CoreMark")) for r in records}) == expected
    sha = digest(archive.read_bytes())
    with zipfile.ZipFile(archive) as z:
        for r in records:
            assert sha == r["archive_sha256"]
            data = z.read(r["capture_path"])
            assert digest(data) == r["capture_sha256"]
            capture = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
            sample = capture[int(r["perf_done_sample"]) + 1]
            assert len(capture) == int(r["sample_count"]) + 1
            assert sample["u_cpu_demo/perf_done"] == "1"
            for signal, key in (("cycle","cycles"), ("retired","retired"),
                                ("branch","branches"), ("taken","taken"),
                                ("stall","total_stall" if rf4 else "stall"),
                                ("branch_stall","branch_stall")):
                v = sample["u_cpu_demo/perf_" + signal + "_count[31:0]"]
                assert int(v) == int(r[key]), (r["cpu"], key, v, r[key])
                if rf4 and key in ("total_stall", "branch_stall"):
                    assert int(r[key]) == int(r["reference_m2_"+key])
                elif not rf4 and key in ("cycles", "stall", "branch_stall"):
                    assert int(r[key]) == int(r["m2_"+key])
            if not rf4:
                for key in ("retired","branches","taken"):
                    assert int(r[key]) == int(r["cpu_a_"+key])
    print(stem, expected, "captures verified")

def check_model_tables(root=ROOT):
    ex = root / "experiments/embench_1m/results"
    base = {r["benchmark"]:r for r in rows(ex / "cpu_a_measured.csv")}
    preds = {(r["benchmark"],r["cpu"]):r for r in rows(ex / "predictions_summary.csv")}
    captures = rows(HERE / "Embench_FPGA_validation.csv")
    assert len(base) == 17 and len(preds) == 85
    for r in captures:
        p = preds[r["benchmark"],r["cpu"]]
        for k in ("cycles","stall","branch_stall"):
            assert int(r[k]) == int(p["M2_"+k])
        for k in ("retired","branches","taken"):
            assert int(r[k]) == int(base[r["benchmark"]][k])
    for b,r in base.items():
        for k in ("stall","branch_stall"):
            assert int(r[k]) == int(preds[b,"A"]["M2_"+k])
    sod = rows(root / "external_cores/sodor_validation/benchmark_results_all_models/predictions_summary.csv")
    assert len(sod) == 51
    targets = [r for r in sod if r["cpu"] != "SODOR_A"]
    assert len(targets) == 34
    for r in targets:
        assert int(r["rtl_cycles"]) == int(r["M2_cycles"])
    for r in sod:
        for k in ("stall","branch_stall"):
            assert int(r["rtl_"+k]) == int(r["M2_"+k])
    print("102 target cycle counts and 136 cases for each stall metric verified")

def check_reports():
    for r in rows(HERE / "rf1.csv"):
        folder = HERE / ("CPU_" + r["cpu"])
        t = (folder / "timing_summary.rpt").read_text()
        u = (folder / "utilization_hierarchical.rpt").read_text()
        match = re.search(r'WNS\(ns\).*\n[^\n]+\n([^\n]+)', t)
        v = match[1].split()
        assert float(v[0]) == float(r["wns_ns"])
        assert float(v[4]) == float(r["whs_ns"])
        assert float(v[1]) == float(v[5]) == float(v[9]) == 0
        assert "All user specified timing constraints are met." in t
        hz = re.search(r'^\s*clk_out1_clk_wiz_0\s+\{[^}]+\}\s+\S+\s+(\S+)', t, re.M)
        assert float(hz[1]) == float(r["mhz"])
        line = next(s for s in u.splitlines() if re.match(r'^\|\s+u_cpu_demo\s+\|', s))
        values = [s.strip() for s in line.split("|")[1:-1]]
        assert [int(values[i]) for i in (2,6,7)] == [int(r[k]) for k in ("lut","ff","ramb36")]
        print(r["cpu"], "timing and subsystem resources verified")

def check_sources():
    for line in (HERE / "design.sha256").read_text().splitlines():
        sha, path = line.split("  ", 1)
        assert digest((ROOT / path).read_bytes().replace(b"\r\n", b"\n")) == sha, path
    print("130 RF1 source and configuration hashes verified")

if __name__ == "__main__":
    check_capture("Embench_FPGA_validation", 68)
    check_capture("CoreMark_RF4_validation", 5, rf4=True)
    check_model_tables()
    check_reports()
    check_sources()
