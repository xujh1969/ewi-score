// Keep the two WASM sessions isolated.
delete globalThis.navigator;
delete globalThis.fetch;
const fs=require('fs'),cp=require('child_process');
const [,,file,prefix,stage]=process.argv;
if(!stage){
  for(const step of ['import','reopen'])
    cp.execFileSync(process.execPath,[__filename,file,prefix,step],{stdio:'inherit'});
}else{
 const W=require(require.resolve('webmscore',{paths:[process.cwd()]}));
 (async()=>{
  await W.ready;
  const first=stage==='import';
  const s=await W.load(first?'musicxml':'mscz',new Uint8Array(fs.readFileSync(first?file:prefix+'.mscz')));
  fs.writeFileSync(prefix+'.'+stage+'.xml',await s.saveXml());
  if(first)fs.writeFileSync(prefix+'.mscz',await s.saveMsc('mscz'));
  s.destroy();process.exit(0);
 })().catch(err=>{console.error(String(err));process.exit(1)});
}
