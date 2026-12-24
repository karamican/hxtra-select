 const data=await new Promise((resolve,reject)=>{
  const src=URL.createObjectURL(new Blob([document.querySelector('#worker').textContent],{type:'text/javascript'}));
  const w=new Worker(src);
  URL.revokeObjectURL(src);
  function finish(msg){
   w.terminate();
   if(msg.error)reject(Error(msg.error));
   else {
    setRam(msg.plan,msg.ramError);
    resolve(new Blob([msg.bytes],{type:'application/octet-stream'}));
   }
  }
  w.onerror=()=>finish({error:'Could not start the builder. Check your connection and try a desktop browser.'});
  w.onmessage=({data})=>{
   if(data.status)$('state').textContent=data.status;
   else finish(data);
  };
  w.postMessage({file,art:parts[1],config,archive:$('engine').textContent});
 });
