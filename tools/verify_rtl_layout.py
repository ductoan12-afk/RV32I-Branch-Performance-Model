#!/usr/bin/env python3
"""Check the cleaned RF1 project layout without opening Vivado."""
import csv
import re
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FPGA = ROOT / "rtl" / "fpga"
PART = "xc7vx485tffg1761-2"
PROJ_TOP = "rv32i_top_mmio_demo_vc707"
EXPECTED = {
    "A": (22, "tb_cpuA_stall_counter"),
    "C": (24, "tb_cpuC_stall_counter"),
    "C1": (23, "tb_cpuC1_interaction_all"),
    "C2": (23, "tb_cpuC2_interaction_all"),
    "C3": (23, "tb_cpuC3_interaction_all"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def option(node, name):
    return node.find(f".//Option[@Name='{name}']").attrib["Val"]


def main():
    with (ROOT / "evidence/paper/rf1.csv").open(newline="") as stream:
        clocks = {row["cpu"]: float(row["mhz"]) for row in csv.DictReader(stream)}
    manifest = set()
    for line in (ROOT / "evidence/paper/design.sha256").read_text().splitlines():
        sha, path = line.split("  ", 1)
        require(re.fullmatch(r"[0-9a-f]{64}", sha), f"Invalid digest: {path}")
        require(path not in manifest, f"Duplicate manifest entry: {path}")
        manifest.add(path)
    design = set()

    for config, (expected_count, sim_top) in EXPECTED.items():
        name = "CPU_" + config
        cpu = FPGA / name
        project = ET.parse(cpu / (name + ".xpr")).getroot()
        require(option(project, "Part") == PART, f"{name}: wrong part")
        sources = project.find(".//FileSet[@Name='sources_1']")
        sim = project.find(".//FileSet[@Name='sim_1']")
        constraints = project.find(".//FileSet[@Name='constrs_1']")
        require(option(sources, "TopModule") == PROJ_TOP, f"{name}: wrong design top")
        require(option(sim, "TopModule") == sim_top, f"{name}: wrong simulation top")
        paths = []
        for entry in project.findall(".//File"):
            ref = entry.attrib["Path"]
            require(ref.startswith("$PPRDIR/"), f"{name}: nonportable source path: {ref}")
            dest = (cpu / ref.removeprefix("$PPRDIR/")).resolve()
            require(dest.is_relative_to(cpu.resolve()) and dest.is_file(),
                    f"{name}: missing or external project source: {ref}")
            paths.append(dest)
        require(len(set(paths)) == len(paths), f"{name}: duplicate project source")
        active = {p.resolve() for p in cpu.glob("rtl/*.sv")}
        active |= {p.resolve() for p in cpu.glob("constraints/*.xdc")}
        active |= {p.resolve() for p in cpu.glob("ip/*/*.xci")}
        require(len(list(cpu.glob("rtl/*.sv"))) == expected_count, f"{name}: wrong RTL count")
        require(active.issubset(paths), f"{name}: design source not included in project")
        require((cpu / "memory_init/alu_ref.hex").resolve() in paths,
                f"{name}: required data initialization missing")
        require((cpu / "sim" / (sim_top + ".sv")).resolve() in paths,
                f"{name}: simulation top source missing")
        require(option(constraints, "TargetConstrsFile") ==
                "$PPRDIR/constraints/rv32i_top_mmio_demo_vc707.xdc",
                f"{name}: incorrect target constraint file")
        design |= {p.relative_to(ROOT).as_posix() for p in active}
        clock = ET.parse(cpu / "ip/clk_wiz_0/clk_wiz_0.xci").getroot()
        ns = {"spirit": "http://www.spiritconsortium.org/XMLSchema/SPIRIT/1685-2009"}
        requested = clock.find(".//spirit:configurableElementValue[@spirit:referenceId='PARAM_VALUE.CLKOUT1_REQUESTED_OUT_FREQ']", ns)
        require(requested is not None and float(requested.text) == clocks[config],
                f"{name}: clock requested by IP differs from RF1 evidence")
        print(f"PASS {name}: {expected_count} RTL files, {len(paths)} project references, {clocks[config]:g} MHz")

    require(design == manifest and len(design) == 130, "RF1 project/manifest coverage mismatch")
    print("PASS: 130 design/configuration paths and five project layouts. Static checks only; no Vivado run.")


if __name__ == "__main__":
    main()
