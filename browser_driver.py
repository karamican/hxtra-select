"""Execute the desktop build in a fresh Pyodide worker, replacing subprocess calls."""
import contextlib, io, os, sys, runpy, json, zlib, functools, gc
from pathlib import Path
from js import notifyStep
sys.path[:0]=['/repo','/repo/tools','/repo/tools/sharc']
import build, hxf, m4asm, browser_modules
m4asm.assemble_module=functools.partial(browser_modules.lookup,json.loads(Path('modules.json').read_text()))

def run(executable,script,*args):
    notifyStep(Path(script).stem)
    stream=io.StringIO()
    sys.argv=[script,*args]
    try:
        with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
            runpy.run_path(script,run_name='__main__')
    except SystemExit as exc:
        if exc.code not in (0,None):
            raise RuntimeError(stream.getvalue()[-320:]+str(exc)) from exc
    gc.collect()
    return stream.getvalue()

def execute(config):
    flags=config['flags']
    os.environ.update({f:'1' for f in flags if f!='HX_NAM'})
    os.environ['HX_NAM_SLOTS']=str(config['slots'])
    if 'HX_BOOT_LINE' in flags:
        os.environ['HX_SPLASH_TEXT']=config['line']
    if Path('art.png').exists():
        import patch_splash
        if patch_splash.png_size('art.png') not in ((320,181),(320,240)):
            raise ValueError('Use a 320 × 181 or 320 × 240 PNG.')
        os.environ['HX_SPLASH']='/repo/art.png'
    build.run=run
    sys.argv=['build.py','stock.hxf','--no-check','-o','result.hxf']
    try:
        build.main()
    except SystemExit as exc:
        raise RuntimeError(str(exc)) from exc
    notifyStep('readback')
    payload=next(raw for tag,_,_,raw in hxf._chunks(Path('result.hxf').read_bytes()) if tag==b'data')
    if zlib.decompress(payload)!=Path('build/nam_lite.l6ia').read_bytes():
        raise ValueError('Output readback mismatch')
execute(json.loads(config_json))
