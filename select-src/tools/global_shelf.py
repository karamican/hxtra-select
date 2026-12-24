"""Experimental HX Stomp 3.80 GlobalEQ.unbal low-band replacement."""
import struct
import patch_amp as pa
import patch_comp as pc

NAME = 'HXtra_GlobalShelfStereo'

def database(raw):
    # Reuse the stock model-table area for the enlarged string section.
    # The new descriptor table follows all original records.
    orig = pa.parse_entry3_full(raw)
    assert orig['models'][1]['name'] == 'HD2_EQParametricStereo'
    extended, ids = pc.e3_add_strings(raw, [NAME])
    h = list(struct.unpack_from('<10I', extended))
    assert h[8:10]==[153600,125]
    ident=h[7]
    out=bytearray(extended)
    if h[6]==105216:
        start=h[3]
        end=start+((h[5]+3)&~3)
        assert start>=len(raw) or start>=pc.STOCK_E3_END
        assert h[5]+512<=h[8]
        out[512:h[8]]=extended[start:start+h[5]].ljust(h[8]-512,b'\0')
        h[3],h[6]=512,start
        out[start:end]=extended[105216:153600].ljust(end-start,b'\0')
        assert start+56*(ident+1)<=end
    else:
        end=h[6]+56*ident
        out[end:end]=bytes(56)
        pc.move_offsets(out,h,lambda a:a+56 if a>=end else a)
    desc=orig['models'][1]['words'].copy()
    desc[2],desc[3],desc[13]=ids[NAME],ident,ident
    for field,size in ((10,240),(11,384),(1,36)):
        offset=desc[field]
        desc[field]=len(out)
        out.extend(raw[offset:offset+size])
    struct.pack_into('<14I',out,h[6]+56*ident,*desc)
    h[7]+=1
    # Global slot's allowlist and default. Leave stereo FX slot 1 alone.
    slot = h[8]+98*32
    key,num,path,n,off,default = struct.unpack_from('<6I',out,slot+8)
    assert orig['strings'][key]=='GlobalEQ.unbal' and (num,path,n,default)==(98,94,1,1)
    assert struct.unpack_from('<I',out,off)==(1,)
    for loc in (off,slot+28):
        struct.pack_into('<I',out,loc,ident)
    h[2]=len(out)
    struct.pack_into('<10I',out,0,*h)
    check=pa.parse_entry3_full(out)
    assert pc.models_view(orig)==pc.models_view({'models':check['models'][:-1]})
    assert all(dict(x,off=0)==dict(y,off=0) for x,y in zip(check['models'][-1]['params'],check['models'][1]['params']))
    slots=pc.slot_lists(raw)
    slots[98]=(ident,)
    assert pc.slot_lists(out)==slots
    return bytes(out)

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
    clone=eb.blob(w,2)
    ref=eb.blob(w,458)
    assert eb.top_type(ref)==eb.top_type(clone)==0x600012
    members=eb.parse_composite(eb.blob(w,0),0x600012)['members']
    assert all(members[i]["type_id"]==0x102 for i in [2,7,12,15])
    dest=pair(clone,3,1,2)
    source=pair(ref,1,2)
    assert dest==[104,112] and source==[54,62]
    assert all(ref[j]==5 for j in source) and all(clone[j]==7 for j in dest)
    # Change only the two low-band type initializers in the new graph.
    for index in dest:
        clone[index]=21
    n,d=w[2],w[3]
    end=d+2*n
    assert w[4]==end
    out=bytearray(raw[:end*4]+bytes(8)+raw[end*4:])
    for i in range(n):
        length,start=w[d+2*i:d+2*i+2]
        assert start>=end or start+length<=d
        struct.pack_into('<II',out,4*(d+2*i),length,start+2*(start>=end))
    struct.pack_into('<II',out,4*end,len(clone),len(out)//4)
    out.extend(struct.pack('<%dI'%len(clone),*clone))
    struct.pack_into('<4I',out,8,n+1,d,end+2,len(out)//4)
    assert len(out)<=pa.E4_MAX
    after=memoryview(out).cast('I')
    assert after[end+2:len(w)+2]==w[end:]
    assert eb.blob(after,n)==clone
    return bytes(out)

import sys,block3
from pathlib import Path
def asm(dm,pm):
    text=(Path(__file__).resolve().parents[1]/'src/sharc/shelf.asm').read_text()
    return pa.sasm.assemble(text.replace('EQ_DM',hex(dm)).replace('EQ_PM',hex(pm)),'shelf.asm')
def dsp_size():
    secs,_=asm(0xe4850,0xe0000)
    return 22, sum(len(s.words) for s in secs if s.kind=='pm')

def extend_dispatch(raw,dm,syms):
    # Copy all existing targets verbatim, including the stock peak.
    # Only the new 22nd case enters the Q switch. The bounds check
    # still handles any unknown type using the original fallback.
    tag=struct.pack('<6I',4,272,0xc72dc,0x60a666,0x60a686,0x60a6a8)
    if raw.count(tag)!=1:
        raise ValueError('Unexpected EQ table')
    targets=list(struct.unpack_from('<21I',raw,raw.index(tag)+12))
    assert targets[5]==syms['LOW_SHELF'] and targets[7]==syms['PEAK']
    # VISA short words at 0x60a64c, I4 = table and R15 = exclusive limit.
    def dispatch(base,count):
        return struct.pack('<5H',0x0f14,base>>16,base&65535,0x0f8f,count)
    old=dispatch(0xc72dc,21)
    if raw.count(old)!=1:
        raise ValueError('Unexpected 48 kHz EQ selector')
    return raw.replace(old,dispatch(dm,22)),pa.pack_init_l32(dm,targets+[syms['EQ_DISPATCH']])

def patch(image):
    dm,pm=block3.place('HX_SHELF')
    secs,syms=asm(dm,pm)
    raw=pa.l6ia.swap32(pa.get_entry_swapped(image,2))
    raw,blocks=extend_dispatch(raw,dm,syms)
    for sec in secs:
        assert sec.kind=='pm'
        blocks+=pa.pack_init_l48(sec.addr,sec.words)
    a=database(pa.get_entry_swapped(image,3))
    b=graphs(pa.get_entry_swapped(image,4))
    assert struct.unpack_from('<I',a,28)==struct.unpack_from('<I',b,8)
    return pa.l6ia.rebuild_archive(image,{2:pa.l6ia.swap32(pa.inject_sharc_ldr_blocks(raw,blocks)),3:a,4:b})[0]
if __name__=='__main__':
    Path(sys.argv[2]).write_bytes(patch(Path(sys.argv[1]).read_bytes()))
