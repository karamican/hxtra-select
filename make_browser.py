"""Regenerate docs/index.html using Python, Zig and a local stock image."""
import os,sys,json,struct,tempfile,functools,contextlib,itertools,io
from pathlib import Path
import selector as s
import browser_modules as bm
import patch_menu as pm, patch_amp as pa, m4asm, m4cache

project = s.PROJECT
stock = str(Path(sys.argv[1]).resolve())
assert s.hashlib.md5(Path(stock).read_bytes()).hexdigest() in s.build.STOCK_MD5
os.chdir(s.ROOT)
os.environ['HX_ZIG']='1'
cache = {}
native = m4asm.assemble_module
def collect(src,include=()):
    key,data,values = bm.inputs(src,include)
    if key not in cache:
        with tempfile.TemporaryDirectory() as d:
            for name,text in data.items():
                (Path(d)/name).write_text(text)
            code,symbols = native(src,(d,*include[1:]))
        offsets=[]
        for i in range(len(values)):
            word=struct.pack('<I',0x28abc001+4*i)
            assert code.count(word)==1,(key,word)
            offsets.append(code.index(word))
        cache[key]=[code.hex(),symbols,offsets]
    result=bm.restore(cache[key],values)
    if values and result!=native(src,include):
        raise ValueError('Assembly comparison failed for '+key)
    return result
m4asm.assemble_module=collect
def prepare(nam):
    image=m4cache.image(stock,nam)
    @functools.lru_cache(None)
    def load(n):
        return pa.get_entry_swapped(image,n)
    def apply(flags):
        with contextlib.redirect_stdout(io.StringIO()):
            pm.menu_entries(load,env={f:'1' for f in flags})
    settings=[m.FLAG for m in s.features.load() if getattr(m,'SETTINGS',())]
    print(settings,flush=True)
    for bits in itertools.product([0,1],repeat=len(settings)):
        apply(list(itertools.compress(settings,bits)))
    for f in sorted(s.FLAGS-{'HX_NAM','HX_NUMBERS'}):
        apply([f])
    # Cover independent modules with and without the virtual settings engine.
    for flag in sorted(s.FLAGS-{'HX_NAM','HX_NUMBERS'}):
        apply(['HX_DSP_METER',flag])
    apply(['HX_DSP_METER','HX_GR','HX_NUMBERS'])
    for flags in [['HX_GR'],['HX_GR','HX_NUMBERS'],['HX_BREATHING_LINE','HX_GR'],['HX_TUNER','HX_LABEL_COLOR'],s.FLAGS-{'HX_NAM'}]:
        apply(flags)
prepare(False)
prepare(True)
from collections import Counter
print(Counter(k.split(':')[0] for k in cache))
(project/'browser-cache.tmp').write_text(json.dumps(cache,sort_keys=True,separators=(',',':')))
