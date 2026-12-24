// The plan is valid only for the last successful build and current selection.
let ramPlan=null, retryLoader=null, resumeOnce=null;
function resetRetry(){
 retryLoader=null;
 resumeOnce=null;
 $('ramOverride').hidden=true;
 $('ramSlow').hidden=true;
 $('ramRetry').hidden=true;
 $('ramStart').hidden=false;
 $('ramError').hidden=true;
 $('ramError').textContent='';
}
const ramText=text=>{$('ramStatus').textContent=text};
function setRam(plan,error){
 resetRetry();
 ramPlan=plan||null;
 $('ramLink').hidden=$('ramPanel').hidden=!plan&&!error;
 $('ramLink').textContent=error?'RAM test unavailable · Details':'Test over USB · Run from RAM';
 $('ramStart').disabled=!plan||!navigator.usb;
 ramText(error?'RAM test unavailable. '+error:!navigator.usb?'Open the HTTPS site in desktop Chrome or Edge for WebUSB.':'');
}
function promptOff(){
 $('ramNext').hidden=true;
 $('ramNext').onclick=null;
}
const stages={
 reboot:'Restarting your Stomp in update mode',dfu:'Sending the temporary loader',
 loader:'Checking the RAM loader',emmc:'Checking installed firmware',
 upload:'Transferring and verifying RAM',start:'Starting the firmware'
};
$('ramStart').onclick=()=>runRam(null);
$('ramRetry').onclick=()=>{if(retryLoader)runRam(retryLoader)};
$('ramSlow').onclick=()=>{if(retryLoader)runRam(retryLoader,true)};
$('ramOverride').onclick=()=>{
 if(!resumeOnce)return;
 if(confirm('Only continue if your standard HX Stomp has original 3.80.0 installed and you have backed up your data. The loader cannot verify internal storage. The pedal may hang or stay dark until you power cycle it. Run this build from RAM once without the stock check?'))
  runRam(null,false,resumeOnce);
};
async function runRam(previous,slow=false,resume=null){
 if(!ramPlan||!navigator.usb||$('form').disabled)return;
 resetRetry();
 $('form').disabled=true;
 $('ramStart').disabled=true;
 ramText('Choose your standard HX Stomp.');
 try{
  let skipped=false;
  if(resume){
   const result=await resume();
   skipped=result?.skipped===true;
  }else await RAMRUN.run({
   usb:navigator.usb,plan:ramPlan,loader:Uint8Array.from(atob(slow?'%%SLOW%%':'%%DFU%%'),c=>c.charCodeAt(0)),
   strictStomp:true,retryLoader:previous,
   stage:s=>{$('ramStatus').dataset.stage=s;ramText(stages[s]+'…')},
   progress:f=>ramText(stages[$('ramStatus').dataset.stage]+' '+Math.round(f*100)+'%'),
   ask:s=>new Promise(resolve=>{
    const dfu=s==='dfu';
    ramText(dfu?'Click Continue and select the Stomp in update mode (LPC, 1FC9:000C).':'Click Continue and select the RAM loader (1209:0001).');
    $('ramNext').hidden=false;
    $('ramNext').onclick=()=>{promptOff();resolve()};
   }),
   unask:promptOff
  });
  ramText((skipped?'Stock verification skipped. ':'')+'RAM transfer complete. Check the pedal. Power cycle to return to installed firmware.');
 }catch(e){
  if(e.code==='emmc'){
   $('ramError').textContent=e.message;
   $('ramError').hidden=false;
   retryLoader=e.retryLoader||null;
   $('ramRetry').hidden=!retryLoader;
   resumeOnce=e.resumeOnce||null;
   $('ramOverride').hidden=!resumeOnce;
   $('ramSlow').hidden=e.emmcStatus!==0x10b;
   if(resumeOnce){
    $('ramStart').hidden=true;
    ramText((e.emmcStatus===0x10b?'Try the experimental lower speed first. Follow both USB prompts. ':'')+'Keep the pedal connected. Skipping verification risks a hang or blank screen. Only use it with original 3.80.0 installed.');
    return;
   }
   $('ramStart').hidden=!!retryLoader;
   ramText(retryLoader?'Keep the Stomp connected. Retry verification restarts the temporary loader and checks again. Follow both USB prompts. Your build is still ready.':'Stopped before transfer. Check that the installed firmware is stock 3.80.0.');
   return;
  }
  const detail=e.code==='busy'?'Close HX Edit and Line 6 Updater.':e.message;
  ramText('RAM run stopped. '+detail+' If the screen stays dark, power cycle the Stomp.');
 }finally{
  promptOff();
  $('form').disabled=false;
  $('ramStart').disabled=!ramPlan;
 }
};
