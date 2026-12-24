const runtime='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';
const messages={
 nam_multi:'Building NAM',patch_menu:'Applying display and control settings',
 l6ia_verify:'Checking firmware sections',hxf:'Packing firmware',readback:'Verifying output'
};
self.notifyStep=step=>postMessage({status:(messages[step]||'Applying '+step.replace(/^patch_/,'').replaceAll('_',' '))+'…'});
self.onmessage=async({data:{file,art,config,archive}})=>{
 try{
  const stock=await file.arrayBuffer();
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',stock)),b=>b.toString(16).padStart(2,'0')).join('');
  if(hash!=='a56d2be006e7ecb5bbaf93ca0d7759653b654871720f330c232bfe1f2b3fdbfc')
    throw Error('Choose the unchanged standard HX Stomp 3.80.0 file.');
  if(!config.flags.length)return postMessage({bytes:stock},[stock]);
  if(art?.size>2000000)throw Error('Use a PNG under 2 MB.');
  postMessage({status:'Loading Python and NumPy from jsDelivr…'});
  importScripts(runtime+'pyodide.js');
  const p=await loadPyodide({indexURL:runtime});
  await p.loadPackage('numpy');
  p.FS.mkdir('/repo');
  p.FS.chdir('/repo');
  p.unpackArchive(Uint8Array.from(atob(archive),c=>c.charCodeAt(0)),'zip');
  p.FS.writeFile('stock.hxf',new Uint8Array(stock));
  if(art)p.FS.writeFile('art.png',new Uint8Array(await art.arrayBuffer()));
  p.globals.set('config_json',JSON.stringify(config));
  p.runPython("exec(open('browser_driver.py').read())");
  const out=p.FS.readFile('/repo/result.hxf');
  // A plan failure must not discard a valid download.
  let plan,ramError;
  postMessage({status:'Preparing the optional RAM test…'});
  try{
   p.runPython("run('', 'tools/hxf_ram.py', 'plan', 'result.hxf', '--stock', 'stock.hxf', '--out', 'ram')");
   const meta=JSON.parse(p.FS.readFile('/repo/ram/plan.json',{encoding:'utf8'}));
   plan={checks:meta.checks,regions:meta.regions.map(({addr,label,file})=>({
    addr,label,bytes:p.FS.readFile('/repo/ram/'+file)
   }))};
  }catch(e){ramError=String(e.message||e).trim().split('\n').pop()}
  postMessage({bytes:out.buffer,plan,ramError},[out.buffer,...(plan?plan.regions.map(r=>r.bytes.buffer):[])]);
 }catch(e){postMessage({error:String(e.message||e).trim().split('\n').slice(-2).join(' ')})}
};
