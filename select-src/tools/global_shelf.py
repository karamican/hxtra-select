"""Experimental HX Stomp 3.80 GlobalEQ.unbal low-band replacement."""
import struct
import patch_amp as pa
def pair(blob, gain, freq, q=None):
    """Trace both channels from the slot map through writer nodes to init constants."""
    p=blob[blob[6]:blob[6]+blob[7]]
    def paths(slot,pid):
        src,= [p[i] for i in range(p[6],p[8],4) if p[i+2]==slot]
        result=set()
        for i in range(p[4],p[6],4):
            if p[i]!=src: continue
            node=p[0]+10*p[i+1]
            assert p[node+3]==1
            path,key,count=p[p[node]:p[node]+3]
            assert key==pid and count==1 and blob[path]==1
            result.add(path)
        return result
    targets=paths(gain,3)
    assert len(targets)==2 and paths(freq,2)==targets
    if q: assert paths(q,4)==targets
    result=[]
    for i in range(blob[10],blob[4],4):
        path,pid,ptr,count=blob[i:i+4]
        if path in targets and pid==1:
            assert count==1 and blob[ptr]==1
            result.append(ptr+1)
    assert len(set(result))==len(result)==2
    return sorted(result)

def verify_graphs(raw):
    eb=pa.entry4_blob
    w=memoryview(raw).cast('I')
    assert list(w[:2])==[0x28267e5e,4] and w[5]==len(w)
    parametric=eb.blob(w,2)
    ref=eb.blob(w,458)
    assert eb.top_type(ref)==eb.top_type(parametric)==0x600012
    members=eb.parse_composite(eb.blob(w,0),0x600012)['members']
    assert all(members[i]["type_id"]==0x102 for i in [2,7,12,15])
    dest=pair(parametric,3,1,2)
    source=pair(ref,1,2)
    assert dest==[104,112] and source==[54,62]
    assert all(ref[j]==5 for j in source) and all(parametric[j]==7 for j in dest)

def redirect_peak(raw, target, symbols):
    # Match the original L32 block and its dispatch entries, including
    # both adjacent handlers. Keep the graph, parameter IDs and registry
    # untouched. Never search for an isolated address in the payload.
    signature=struct.pack('<13I',4,272,0xc72dc,
        0x60a666,0x60a686,0x60a6a8,0x60a6d4,0x60a717,
        symbols['LOW_SHELF'],0x60a7ce,symbols['PEAK'],0x60a896,0x60a8c6)
    if raw.count(signature)!=1:
        raise ValueError('Unexpected 3.80 EQ dispatch table')
    off=raw.index(signature)+4*(3+7)
    return raw[:off]+struct.pack('<I',target)+raw[off+4:]

import sys,block3
from pathlib import Path
def asm(dm,pm):
    text=(Path(__file__).resolve().parents[1]/'src/sharc/shelf.asm').read_text()
    return pa.sasm.assemble(text.replace('EQ_DM',hex(dm)).replace('EQ_PM',hex(pm)),'shelf.asm')
def dsp_size():
    secs,_=asm(0xe4850,0xe0000)
    return tuple(sum(len(s.words) for s in secs if s.kind==k) for k in ('dm','pm'))
def patch(image):
    secs,syms=asm(*block3.place('HX_SHELF'))
    raw=pa.l6ia.swap32(pa.get_entry_swapped(image,2))
    blocks=[]
    for sec in secs:
        blocks+=(pa.pack_init_l48 if sec.kind=='pm' else pa.pack_init_l32)(sec.addr,sec.words)
    raw=redirect_peak(raw,syms['EQ_DISPATCH'],syms)
    db=pa.parse_entry3_full(pa.get_entry_swapped(image,3))
    model=db['models'][1]
    assert model['name']=='HD2_EQParametricStereo' and model['words'][13]==2
    assert model['params'][1]['name']=='LowQ' and model['params'][1]['min'] < 3.1484375 < model['params'][1]['max']
    verify_graphs(pa.get_entry_swapped(image,4))
    return pa.l6ia.rebuild_archive(image,{2:pa.l6ia.swap32(pa.inject_sharc_ldr_blocks(raw,blocks))})[0]
if __name__=='__main__':
    Path(sys.argv[2]).write_bytes(patch(Path(sys.argv[1]).read_bytes()))
