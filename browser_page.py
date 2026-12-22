"""Build the static page from the module cache, never bundling an input image."""
import io,json,zipfile,base64,re
from pathlib import Path
import selector as s
root=s.PROJECT
def read(name):return (root/name).read_text(encoding='utf8')
sources=json.loads(re.search(r'var SOURCES = (\[.*?\]);',read('web/firmware-worker.js'),re.S)[1].replace(',\n]',']'))
sources=set(sources)-{'tools/ramboot/ramboot-hook.bin','tools/hxf_ram.py'}
sources.update(p.relative_to(root/'select-src').as_posix() for p in (root/'select-src').rglob('*') if p.suffix in ('.py','.s','.asm'))
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w') as archive:
    def add(name,data):
        archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    for name in sorted(sources):
        assert name.endswith(('.py','.json','.asm','.s'))
        add(name,(s.ROOT/name).read_bytes())
    add('modules.json',read('browser-cache.tmp'))
    for f in ('browser_modules.py','browser_driver.py'):add(f,read(f))
page=read('selector.html').replace('%%META%%',json.dumps(dict(flags=sorted(s.FLAGS),cost=s.COST,room=s.ROOM)))
page=page[:page.index(' const r=await fetch')]+read('browser_client.js')+' const url='+page.split('data=await r.blob(),url=')[1]
page=page.replace('LOCAL','BROWSER').replace('Start with stock. Only the switches you turn on are included.',"""Choose your features, then select your original <a href="https://line6.com/software/readeula.html?rid=12906">3.80.0 firmware</a>. Everything runs in this tab. Your files stay on your computer.</p>
<p style="color:#ffd096">This fork is 100% vibe coded. The Global EQ low shelf hasn't been tested on hardware. Use at your own risk.""")
page=page.replace('My v5 setup','GR + names + shelf').replace('This tool never connects to your pedal.',"""This tool never connects to your pedal. It loads Python and NumPy from jsDelivr.</p><p><a href="https://github.com/karamican/hxtra-select">Source and instructions</a> · <a href="https://github.com/karamican/hxtra-select/blob/main/LICENSE">GPL-3.0</a>""")
page=page.replace('<script>',f'<script type="text/plain" id="worker">{read("browser_worker.js")}</script><script type="text/plain" id="engine">{base64.b64encode(buf.getvalue()).decode()}</script><script>')
page=page.replace('</style>','a{color:#c3ef79}#state,#warning{overflow-wrap:anywhere}button:disabled{cursor:default}</style>')
(root/'docs/index.html').write_text(page,encoding='utf8')
