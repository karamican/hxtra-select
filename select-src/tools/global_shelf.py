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

def graphs(raw):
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
    # Tag the low Q writers and their initializer counterparts on both sides.
    for path,writer,init in [(13,795,1404),(35,851,1420)]:
        assert parametric[writer:writer+3]==[path,4,1]
        assert parametric[init:init+2]==[path,4]
        parametric[writer+1]=parametric[init+1]=150
    # The stock model is shared with the stereo parametric block. Leave all
    # IDs, slot lists and model records intact. Ordinary Q=0.1 stays a peak.
    length,start=w[w[3]+4:w[3]+6]
    assert length==len(parametric)
    out=bytearray(raw)
    struct.pack_into('<%dI'%length,out,start*4,*parametric)
    assert eb.blob(memoryview(out).cast('I'),2)==parametric
    return bytes(out)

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
    blocks+=pa.wrap_primitive(raw,'0x102:0x8ce8a',0x8ce8a,(syms['ORIG_CTRL_102'],syms['CTRL_102']))
    db=pa.parse_entry3_full(pa.get_entry_swapped(image,3))
    model=db['models'][1]
    assert model['name']=='HD2_EQParametricStereo' and model['words'][13]==2
    assert model['params'][1]['name']=='LowQ' and model['params'][1]['min'] < 3.1484375 < model['params'][1]['max']
    b=graphs(pa.get_entry_swapped(image,4))
    return pa.l6ia.rebuild_archive(image,{2:pa.l6ia.swap32(pa.inject_sharc_ldr_blocks(raw,blocks)),4:b})[0]
if __name__=='__main__':
    Path(sys.argv[2]).write_bytes(patch(Path(sys.argv[1]).read_bytes()))
