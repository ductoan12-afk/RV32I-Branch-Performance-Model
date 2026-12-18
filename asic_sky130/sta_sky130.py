"""Pre-layout static timing analysis of a Yosys JSON netlist mapped to SKY130 HD.

Usage: python3 sta_sky130.py <liberty.lib> <netlist.json> [top]

Model (as used in the paper's ASIC cross-check):
- NLDM delay/transition tables of the liberty file, worst of rise and fall per arc;
- net load = sum of sink input-pin capacitances + 1 fF per sink (2 fF for ports/black boxes);
- 0.1 ns transition at every start point; black-box (memory) outputs start at t = 0;
- flip-flop start points use the clock-to-Q arcs, end points add the setup_rising constraint;
- table lookups clamp at the table edges (no extrapolation).
Prints the worst register-to-register period and the corresponding Fmax.
"""
import collections
import json
import re
import sys

import numpy as np

WIRE = 0.001
IN_SLEW = 0.1


def parse_liberty(path):
    txt = open(path).read()
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S).replace("\\\n", " ")
    toks = re.findall(r'"[^"]*"|[A-Za-z0-9_.\-+!\[\]:\'\*]+|[(){};,]', txt)
    pos = 0

    def block():
        nonlocal pos
        items = []
        while pos < len(toks) and toks[pos] != '}':
            name = toks[pos]; pos += 1
            if name.endswith(':'):
                items.append(('a', name[:-1], toks[pos])); pos += 1
                if toks[pos] == ';': pos += 1
                continue
            if toks[pos] == ':':
                pos += 1; items.append(('a', name, toks[pos])); pos += 1
                if pos < len(toks) and toks[pos] == ';': pos += 1
                continue
            if toks[pos] == '(':
                pos += 1; args = []
                while toks[pos] != ')':
                    if toks[pos] != ',': args.append(toks[pos].strip('"'))
                    pos += 1
                pos += 1
                if pos < len(toks) and toks[pos] == '{':
                    pos += 1; body = block(); pos += 1
                    items.append(('g', name, args, body))
                else:
                    if pos < len(toks) and toks[pos] == ';': pos += 1
                    items.append(('c', name, args))
        return items

    lib = block()[0]
    attrs = lambda b: {i[1]: i[2].strip('"') for i in b if i[0] == 'a'}
    groups = lambda b, n: [i for i in b if i[0] == 'g' and i[1] == n]

    def cplx(b, n):
        for i in b:
            if i[0] == 'c' and i[1] == n: return i[2]

    floats = lambda s: [float(x) for x in re.split(r"[ ,]+", s.strip()) if x]
    tpls = {}
    for g in groups(lib[3], 'lu_table_template'):
        a = attrs(g[3])
        tpls[g[2][0]] = (a.get('variable_1'), a.get('variable_2'), cplx(g[3], 'index_1'), cplx(g[3], 'index_2'))

    def table(g):
        tpl = tpls.get(g[2][0] if g[2] else None, (None, None, None, None))
        i1 = cplx(g[3], 'index_1') or tpl[2]; i2 = cplx(g[3], 'index_2') or tpl[3]; v = cplx(g[3], 'values')
        if v is None: return None
        rows = [floats(r) for r in v]
        x2 = floats(i2[0]) if i2 else None
        return dict(v1=tpl[0], v2=tpl[1], x1=np.array(floats(i1[0]) if i1 else [0.0]),
                    x2=np.array(x2) if x2 else None, val=np.array(rows) if x2 else np.array(rows).reshape(-1))

    cells = {}
    for c in groups(lib[3], 'cell'):
        pins = {}
        for p in groups(c[3], 'pin'):
            a = attrs(p[3]); arcs = []
            for t in groups(p[3], 'timing'):
                ta = attrs(t[3]); tb = {}
                for k in ('cell_rise', 'cell_fall', 'rise_transition', 'fall_transition', 'rise_constraint', 'fall_constraint'):
                    gg = groups(t[3], k)
                    if gg: tb[k] = table(gg[0])
                arcs.append(dict(rel=ta.get('related_pin'), type=ta.get('timing_type', 'combinational'), **tb))
            pins[p[2][0]] = dict(dir=a.get('direction'), cap=float(a.get('capacitance', 0) or 0), arcs=arcs)
        cells[c[2][0]] = dict(pins=pins, ff=bool(groups(c[3], 'ff') or groups(c[3], 'latch')))
    return cells


SLEW_VARS = ('input_net_transition', 'related_pin_transition', 'constrained_pin_transition')


def interp(t, slew, load):
    if t is None: return 0.0
    if t['x2'] is None:
        return float(np.interp(slew if t['v1'] in SLEW_VARS else load, t['x1'], t['val']))
    a = slew if t['v1'] in ('input_net_transition', 'related_pin_transition') else load
    b = load if t['v2'] == 'total_output_net_capacitance' else slew
    rows = [np.interp(b, t['x2'], t['val'][i]) for i in range(len(t['x1']))]
    return float(np.interp(a, t['x1'], rows))


def sta(cells, netlist, top_name):
    mods = json.load(open(netlist))['modules']; top = mods[top_name]
    drv, sinks, info = {}, collections.defaultdict(list), {}
    for pn, p in top['ports'].items():
        for b in p['bits']:
            (drv.__setitem__(b, ('PI', pn)) if p['direction'] == 'input' else sinks[b].append(('PO', pn)))
    for cn, c in top['cells'].items():
        t = c['type']
        if t in cells: dirs = {pn: cells[t]['pins'][pn]['dir'] for pn in c['connections'] if pn in cells[t]['pins']}
        elif t in mods: dirs = {pn: mods[t]['ports'][pn]['direction'] for pn in c['connections']}
        else: dirs = c.get('port_directions', {})
        info[cn] = (t, dirs)
        for pn, bits in c['connections'].items():
            for b in bits:
                if isinstance(b, str): continue
                (drv.__setitem__(b, (cn, pn)) if dirs.get(pn) == 'output' else sinks[b].append((cn, pn)))
    load = {b: sum((cells[info[s[0]][0]]['pins'][s[1]]['cap'] if s[0] != 'PO' and info[s[0]][0] in cells else 0.002) + WIRE
                   for s in ss) for b, ss in sinks.items()}
    arr, slw = {}, {}
    for b, (cn, pn) in drv.items():
        if cn == 'PI' or info[cn][0] not in cells:
            arr[b], slw[b] = 0.0, IN_SLEW
        elif cells[info[cn][0]]['ff']:
            arcs = [a for a in cells[info[cn][0]]['pins'][pn]['arcs'] if a['type'] in ('rising_edge', 'falling_edge')]
            L = load.get(b, 0.0)
            arr[b] = max(max(interp(a.get('cell_rise'), IN_SLEW, L), interp(a.get('cell_fall'), IN_SLEW, L)) for a in arcs)
            slw[b] = max(max(interp(a.get('rise_transition'), IN_SLEW, L), interp(a.get('fall_transition'), IN_SLEW, L)) for a in arcs)
    remaining = {cn for cn, (t, d) in info.items() if t in cells and not cells[t]['ff']}
    progress = True
    while remaining and progress:
        progress = False
        for cn in list(remaining):
            t, d = info[cn]; c = top['cells'][cn]['connections']
            ins = {pn: c[pn][0] for pn in c if d.get(pn) == 'input'}
            if any(not isinstance(b, str) and b not in arr for b in ins.values()): continue
            for opn in [pn for pn in c if d.get(pn) == 'output']:
                ob = c[opn][0]; L = load.get(ob, 0.0); best = (0.0, IN_SLEW)
                for a in cells[t]['pins'][opn]['arcs']:
                    ib = ins.get(a['rel'])
                    if ib is None: continue
                    ia = 0.0 if isinstance(ib, str) else arr[ib]; isl = IN_SLEW if isinstance(ib, str) else slw[ib]
                    dl = max(interp(a.get('cell_rise'), isl, L), interp(a.get('cell_fall'), isl, L))
                    sl = max(interp(a.get('rise_transition'), isl, L), interp(a.get('fall_transition'), isl, L))
                    if ia + dl > best[0]: best = (ia + dl, sl)
                arr[ob], slw[ob] = best
            remaining.discard(cn); progress = True
    if remaining: raise RuntimeError(f"{len(remaining)} cells unresolved (combinational loop?)")
    worst = 0.0
    for cn, (t, d) in info.items():
        if t in cells and cells[t]['ff']:
            for pn, bits in top['cells'][cn]['connections'].items():
                if d.get(pn) != 'input' or isinstance(bits[0], str): continue
                for a in cells[t]['pins'][pn]['arcs']:
                    if a['type'] == 'setup_rising':
                        b = bits[0]
                        su = max(interp(a.get('rise_constraint'), IN_SLEW, slw[b]) if a.get('rise_constraint') else 0.0,
                                 interp(a.get('fall_constraint'), IN_SLEW, slw[b]) if a.get('fall_constraint') else 0.0)
                        worst = max(worst, arr[b] + su)
    return worst


if __name__ == "__main__":
    lib, net = sys.argv[1], sys.argv[2]
    top = sys.argv[3] if len(sys.argv) > 3 else "rv32i_top_mmio_demo"
    period = sta(parse_liberty(lib), net, top)
    print(f"period_ns={period:.3f} fmax_mhz={1000.0 / period:.2f}")
