"""Convert Verilator toggle coverage of the gate-level cpu_core into OpenSTA activity commands.
activity = (0->1 + 1->0 transitions) / window cycles, per net of the dut scope; duty is set to 0.5."""
import re, sys, collections
cov, window, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def demangle(s):
    return re.sub(r'__0([0-9a-f]{2})', lambda m: chr(int(m.group(1), 16)), s)
tog = collections.Counter()
for line in open(cov):
    if not line.startswith('C '):
        continue
    h = re.search(r'\x01h\x02([^\x01\']*)', line).group(1)
    if h != 'TOP.sim_top.dut':
        continue
    o = re.search(r'\x01o\x02([^\x01]*)', line).group(1)
    name, _, _ = o.rpartition(':')
    tog[demangle(name)] += int(line.rsplit(' ', 1)[1])
with open(out, 'w') as f:
    f.write('set n_ok 0\nset n_miss 0\n')
    for n, t in sorted(tog.items()):
        a = t / window
        esc = n.replace('[', '\\[').replace(']', '\\]')
        f.write(f'set_act {{{esc}}} {a:.6g}\n')
print(len(tog), 'nets; total toggles per cycle', round(sum(tog.values()) / window, 1))
