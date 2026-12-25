"""Experimental HX Stomp 3.80 GlobalEQ.unbal low-band replacement."""
import struct, sys
from pathlib import Path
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
        if field==10:
            assert orig['strings'][659]=='TypeState'
            out.extend(struct.pack('<5I',0,527256,659,2,12))
        if field==11:
            assert orig['strings'][663]=='Type'
            out.extend(struct.pack('<8I',0,527256,663,2,13,5,7,7))
    desc[6]=desc[7]=13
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
    assert len(check['models'][-1]['params'])==13
    assert check['models'][-1]['params'][12]['slot']==13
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
    clone=add_type_control(clone)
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


def add_type_control(b):
    """Add one private integer input feeding native filter type (pid 1) on L/R."""
    po,pl,ini,ni,pin,npin,sub,ns=b[6],b[7],b[4],b[5],b[10],b[11],b[8],b[9]
    assert po+pl==pin and pin+4*npin==ini and sub==ini+2*ni and sub+2*ns==len(b)
    assert b[45:47]==[1,0] and b[13:15]==[1,12] and b[35:37]==[1,4]
    pm=b[po:po+pl]
    assert pc.pmap_sizes(pm)==pm[12:18] and pm[21:23]==[12,12]
    def rows(t,n):
        return [pm[i:i+n] for i in range(pm[2*t],pm[2*t]+pm[18+t]*n,n)]
    nodes,edges,slots,states=rows(0,10),rows(2,4),rows(3,4),rows(4,4)
    data,src=len(pm),len(nodes)
    nodes.append([nodes[0][0],0,src,pc.INT_INPUT_OP,1,2,0,0,1,0])
    slots.append([src,12,13,0])
    states.append([src,12,12,0])
    for path in (13,35):
        j=len(nodes)
        nodes.append([len(pm),0,j,1,0,3,3,3,0,0])
        pm.extend([path,1,1])
        edges.append([src,j,0,0])
    for t,table in [(0,nodes),(2,edges),(3,slots),(4,states)]:
        pm[2*t]=len(pm)
        pm[18+t]=len(table)
        for row in table:
            pm.extend(row)
    pm[12:18]=pc.pmap_sizes(pm)
    out=b[:po]+pm
    newpin=len(out)
    out+=b[pin:ini]+[45,13,0,1]
    newini=len(out)
    for tag,o in zip(b[ini:sub:2],b[ini+1:sub:2]):
        assert o<ini
        out.extend([tag,o+(newpin-pin if pin<=o else 0)])
    out.extend([1,po+data,1,po+data+3,1,newpin+4*npin])
    newsub=len(out)
    out+=b[sub:]
    out[newpin+4*npin+2]=len(out)
    out.extend([1,7])  # Default Low Q 0.707 is a peak.
    out[4:12]=[newini,ni+3,po,len(pm),newsub,ns,newpin,npin+1]
    return out

def patch(image):
    a=database(pa.get_entry_swapped(image,3))
    b=graphs(pa.get_entry_swapped(image,4))
    assert struct.unpack_from('<I',a,28)==struct.unpack_from('<I',b,8)
    model=pa.parse_entry3_full(a)['models'][-1]
    assert not pa.pmap_slots_without_param(b,model['words'][13],model['params'])
    return pa.l6ia.rebuild_archive(image,{3:a,4:b})[0]

if __name__=='__main__':
    Path(sys.argv[2]).write_bytes(patch(Path(sys.argv[1]).read_bytes()))
