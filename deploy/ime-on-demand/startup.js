const indicator=document.createElement("div");
indicator.setAttribute("role","status");
indicator.style.cssText="padding:10px 14px;background:#e4f3ff;color:#123e62;border-radius:8px;margin:8px 0;font-size:16px";
indicator.hidden=true;
t.before(indicator);
let pending=0, warmUntil=0;
const post=async(p,b)=>{
  pending++;
  const show=()=>{
    indicator.textContent="aruaru-IME 起動中です。少々お待ちください。 / Starting aruaru-IME. Please wait.";
    indicator.hidden=false;
  };
  const cold=Date.now()>=warmUntil;
  if(cold)show();
  const timer=setTimeout(show,350);
  const started=Date.now();
  try{
    const r=await fetch(BASE+p,{method:"POST",body:JSON.stringify(b)});
    if(!r.ok)throw Error("IME unavailable");
    const result=await r.json();
    warmUntil=Date.now()+600000;
    if(cold)await new Promise(done=>setTimeout(done,Math.max(0,550-(Date.now()-started))));
    if(pending===1)indicator.hidden=true;
    return result;
  }catch(error){
    warmUntil=0;
    indicator.textContent="接続できません。再度入力してください。 / Connection failed. Please try again.";
    indicator.hidden=false;
    throw error;
  }finally{clearTimeout(timer);pending--;}
};
fetch(BASE+HEALTH).then(r=>r.text()).then(x=>{if(x==="ready"&&!pending)warmUntil=Date.now()+600000;}).catch(()=>{});
