"""Make sim_top_gl.sv: same as sim_top.sv, but connects bus signals to the bit-split ports of a gate netlist."""
import re, sys
net, out = sys.argv[1], sys.argv[2]
txt = open(net).read()
hdr = txt[txt.index('module cpu_core'):]
hdr = hdr[:hdr.index(');')]
ports = re.findall(r'\\(\w+)\[(\d+)\]\s|\b(\w+)\b', hdr[hdr.index('(')+1:])
conns = []
seen = set()
for esc, idx, plain in ports:
    if esc:
        conns.append(f'.\\{esc}[{idx}] ({esc}[{idx}])')
    elif plain and plain not in seen:
        seen.add(plain)
        if plain in ('clk',): conns.append('.clk(clk)')
        elif plain == 'reset': conns.append('.reset(rst)')
        elif plain in ('StallF', 'mem_writeM'): conns.append(f'.{plain}({plain})')
        elif plain in ('ZeroE', 'LessE', 'branchE'): conns.append(f'.{plain}()')
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sim_top.sv')).read()
a = src.index('    cpu_core dut'); b = src.index(');', a) + 2
inst = '    cpu_core dut (\n        ' + ',\n        '.join(conns) + ');'
open(out, 'w').write(src[:a] + inst + src[b:])
print(len(conns), 'connections')
