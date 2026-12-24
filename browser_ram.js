// The plan is valid only for the last successful build and current selection.
let ramPlan=null;
const ramText=text=>{$('ramStatus').textContent=text};
function setRam(plan,error){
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
$('ramStart').onclick=async()=>{
 if(!ramPlan||!navigator.usb||$('form').disabled)return;
 $('form').disabled=true;
 $('ramStart').disabled=true;
 ramText('Choose your standard HX Stomp.');
 try{
  await RAMRUN.run({
   usb:navigator.usb,plan:ramPlan,loader:Uint8Array.from(atob('%%DFU%%'),c=>c.charCodeAt(0)),
   strictStomp:true,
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
  ramText('RAM transfer complete. Check the pedal. Power cycle to return to installed firmware.');
 }catch(e){
  const detail=e.code==='busy'?'Close HX Edit and Line 6 Updater.':e.message;
  ramText('RAM run stopped. '+detail+' If the screen stays dark, power cycle the Stomp.');
 }finally{
  promptOff();
  $('form').disabled=false;
  $('ramStart').disabled=!ramPlan;
 }
};
