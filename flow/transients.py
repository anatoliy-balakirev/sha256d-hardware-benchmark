"""Construct an inertial approximation for sensitivity only, from actual per-instance SDF.
No external simulator libraries. Each output gets one rise and one fall delay. This is
a check for glitches missed by zero-delay simulation. Signoff requires a separate flow.
"""
import re,sys,statistics
from pathlib import Path
from collections import defaultdict
assert sys.argv[1] in ('mid','max')
aggregate=statistics.median if sys.argv[1]=='mid' else max
src=Path('placed.v').read_text()
models=Path('cells.v').read_text()
sdf=Path('est.sdf').read_text()
assert '(TIMESCALE 1ns)' in sdf
templates={m[1]:m[0] for m in re.finditer(r'module (\w+)\(.*?endmodule',models,re.S)}
def gettimes(s):
    numbers=re.findall(r'\(([^()]*)\)',s)
    t=[float(x.split(':')[-1])*1000 if x else 0 for x in numbers]
    if len(t)==1: t*=2
    return t
nets=defaultdict(list)
for m in re.finditer(r'\(INTERCONNECT (\S+) \S+ ([^\n]*)',sdf):
    nets[m[1]].append(gettimes(m[2]))
def select(seq,rf):
    x=[d[rf] for d in seq if len(d)>rf and d[rf]>0]
    return aggregate(x) if x else 0
cells={}
for section in sdf.split('(CELL\n')[1:]:
    kind,inst=re.search(r'CELLTYPE "(\w+)"\)\s+\(INSTANCE\s*([^)]*)',section).groups()
    if not inst: continue
    pins=defaultdict(list)
    for m in re.finditer(r'IOPATH \S+ (\w+) ([^\n]*)',section):
        pins[m[1]].append(gettimes(m[2]))
    cells[inst]=(kind,pins)
assert len(cells)>2500
created={}
delays=[]
uncovered=[]
def timed(m):
    cell,inst=m.groups()
    if cell.startswith('LOGIC'): return m[0]
    if inst not in cells: raise ValueError((cell,inst))
    typ,outs=cells[inst]
    assert typ==cell
    model=templates[cell]
    profile=[]
    for name in re.findall(r'\boutput (\w+)',model):
        lines=outs.get(name,[])
        driver=inst+'/'+name
        loads=nets.get(driver,[])
        if not lines:
            if loads: uncovered.append(driver)
            continue
        r,f=[max(1,round(select(lines,k)+select(loads,k))) for k in range(2)]
        if loads: delays.extend((r,f))
        profile.append((name,r,f))
        model,n=re.subn(r'assign '+name+r'\s*=',f'assign #({r},{f}) {name} =',model)
        assert n==1, (cell,inst,name)
    key=(cell,tuple(profile))
    if key not in created:
        newname=f'timing_{len(created)}'
        created[key]=(newname,model.replace('module '+cell+'(', 'module '+newname+'('))
    return ' '+created[key][0]+' '+inst+' ('
timed_src,count=re.subn(r'^ (\w+_X\d+) (\w+) \(',timed,src,flags=re.M)
assert count>2500 and not uncovered, (count,uncovered[:15])
assert not re.search(r'^ (?!LOGIC)\w+_X\d+ ', timed_src,re.M)
print('Timing sensitivity',sys.argv[1],'cells',count,'models',len(created),'median estimated delay (ps)',statistics.median(delays),'max',max(delays))
Path('timed.v').write_text(chr(96)+'timescale 1ps/1ps\n'+timed_src+'\n'+'\n'.join(x[1] for x in created.values())+'\n'+templates['LOGIC0_X1']+'\n'+templates['LOGIC1_X1']+'\n')

