"""Set the origin to the first dump time. OpenSTA otherwise counts the warm-up."""
import re,sys
from pathlib import Path
path = Path(sys.argv[1])
data = path.read_bytes()
assert b'1ps' in data[:256]
ticks = re.compile(rb'^#(\d+)$',re.M)
begin = int(ticks.search(data)[1])
duration = int(sys.argv[2])*195*37037
seen = []
def change(m):
    v = int(m[1])-begin
    seen.append(v)
    return b'#%d'%v
output = ticks.sub(change,data)
assert seen[-1] == duration, (seen[-1],duration)
path.write_bytes(output)
print('Measured waveform length in ps:',duration)
