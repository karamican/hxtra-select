"""Build the static page from the module cache, never bundling an input image."""
import io,json,zipfile,base64,re
from pathlib import Path
import selector as s
root=s.PROJECT
def read(name):return (root/name).read_text(encoding='utf8')
sources=json.loads(re.search(r'var SOURCES = (\[.*?\]);',read('web/firmware-worker.js'),re.S)[1].replace(',\n]',']'))
sources=set(sources)
sources.update(p.relative_to(root/'select-src').as_posix() for p in (root/'select-src').rglob('*') if p.suffix in ('.py','.s','.asm'))
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w') as archive:
    def add(name,data):
        archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    for name in sorted(sources):
        assert name=='tools/ramboot/ramboot-hook.bin' or name.endswith(('.py','.json','.asm','.s'))
        add(name,(s.ROOT/name).read_bytes())
    add('modules.json',read('browser-cache.tmp'))
    for f in ('browser_modules.py','browser_driver.py'):add(f,read(f))
page=read('selector.html').replace('%%META%%',json.dumps(dict(flags=sorted(s.FLAGS),cost=s.COST,room=s.ROOM)))
page=page[:page.index(' const r=await fetch')]+read('browser_client.js')+' const url='+page.split('data=await r.blob(),url=')[1]
page=page.replace('LOCAL','BROWSER').replace('Start with stock. Only the switches you turn on are included.',"""Choose your features, then select your original <a href="https://line6.com/software/readeula.html?rid=12906">3.80.0 firmware</a>. Everything runs in this tab. Your files stay on your computer.</p>
<p style="color:#ffd096">This fork is 100% vibe coded. Shelf v5.1 needs hardware verification. Earlier versions measured as a bell. Test from RAM first. Use at your own risk.""")
page=page.replace('My v5 setup','GR + names + shelf').replace('This tool never connects to your pedal.',"""USB access is optional and starts only with Run from RAM. It loads Python and NumPy from jsDelivr.</p><p><a href="https://github.com/karamican/hxtra-select">Source and instructions</a> · <a href="https://github.com/karamican/hxtra-select/blob/main/LICENSE">GPL-3.0</a>""")
ram=read('browser_ram.js').replace('%%DFU%%',base64.b64encode((root/'tools/ramboot/firmware-ramboot.dfu').read_bytes()).decode())
ram=ram.replace('%%SLOW%%',base64.b64encode((root/'tools/ramboot/verify-slow.dfu').read_bytes()).decode())
page=page.replace('<a id="report"', '<a id="ramLink" hidden href="#ramPanel">Test over USB · Run from RAM</a><a id="report"').replace('#report{display:', '#ramLink:not([hidden]){display:block;margin-top:12px}#report{display:')
page=page.replace('</fieldset>',  '</fieldset>'+read('browser_ram.html'))
page=page.replace('function update(){','function update(){setRam(null);').replace(' const config=cfg()', ' setRam(null);const config=cfg()')
page=page.replace('const groups=',read('web/ramrun.js')+'\n'+ram+'\nconst groups=')
page=page.replace('</style>', '#ramPanel{border-top:1px solid #465051;padding:12px 0;max-width:780px}#ramPanel button{margin:4px 4px 4px 0}#ramOverride{color:#ffd096}#ramStart:enabled,#ramRetry,#ramNext{background:#c3ef79;color:#152114;font-weight:bold}#ramStatus{margin-top:12px;color:#c3ef79;overflow-wrap:anywhere}</style>')
page=page.replace('<script>', f'<script type="text/plain" id="worker">{read("browser_worker.js")}</script><script type="text/plain" id="engine">{base64.b64encode(buf.getvalue()).decode()}</script><script>')
page=page.replace('</style>','a{color:#c3ef79}#state,#warning{overflow-wrap:anywhere}button:disabled{cursor:default}</style>')
(root/'docs/index.html').write_text(page,encoding='utf8')
