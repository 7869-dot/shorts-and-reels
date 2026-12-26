"use strict";
const $ = id => document.getElementById(id);
function el(tag, text, cls) {
  const node=document.createElement(tag);
  if(text!=null) node.textContent=text;
  if(cls) node.className=cls;
  return node;
}
function button(label,action,cls) {
  const b=el("button",label,cls); b.onclick=action; return b;
}
let apiBase=window.VIEWS_API||"",auth="";
let desk, pack, job=0, tab="script", filter=null, pending=false;
async function api(path,opts) {
  const r=await fetch(apiBase+"/api/"+path,{...opts,redirect:"error",
    headers:{...opts?.headers,...(auth?{Authorization:auth}:{})}});
  if(r.status===401) throw Error("Check the studio password.");
  const data=await r.json();
  if(!r.ok) throw Error(typeof data.detail==="string"?data.detail:"Check the topic and try again.");
  return data;
}
function notice(msg){$("notice").textContent=msg}
function modal(title,...nodes){
  $("modalTitle").textContent=title;
  $("modalBody").replaceChildren(...nodes);
  $("modal").showModal();
}
$("close").onclick=()=>$("modal").close();
function settings(){
  if(apiBase||location.hostname.endsWith(".onrender.com")){
    modal("Render settings",el("p",desk.configured?
      (desk.temporary?"Temporary storage. Use only a free Gemini project with billing disabled. Export drafts immediately.":"API key configured on Render. The studio allows 10 attempts per UTC month. Save a copy of important drafts."):
      "Preview mode. Set GEMINI_API_KEY in Render Environment. Use a free project with billing disabled on temporary storage."));
    return;
  }
  const link=el("a","Open Gemini API keys ↗");
  link.href="https://aistudio.google.com/apikey";link.target="_blank";link.rel="noopener noreferrer";
  modal("Gemini API",el("p",desk.configured?"Key loaded on the server. API access is checked only when you generate.":"Preview mode. In Command Prompt, stop the server with Ctrl+C. Restart it with the command below and paste the key into the hidden terminal prompt."),
    el("code","python desk.py --key"),el("p","Never put a key in the topic. Only submit public ideas. Drafts are saved in runtime/newsroom inside your project folder, which may sync through OneDrive."),link);
}
$("key").onclick=settings;
async function status(){
  desk=await api("desk");
  $("state").textContent=desk.configured?"Gemini configured":"Set up API";
  $("key").querySelector("i").classList.toggle("ready",desk.configured);
}
async function load(id){
  try{
    const p=await api("draft/"+id);
    pack=p;job=id;tab="script";filter=null;render();
  }catch(e){notice(e.message)}
}
$("library").onclick=async()=>{
  await status();
  const items=[...desk.history,{id:0,day:"Sample",title:"The cost of an AI video"}];
  modal("My drafts",...items.map(d=>button(d.day+" · "+d.title,()=>{
    $("modal").close();load(d.id);
  },"draft")));
};
function showSources(){
  const list=$("sources");list.replaceChildren();
  const docs=pack.doc.sources.filter(s=>!filter||s.id===filter);
  $("all").hidden=!filter;
  let checked=0;
  for(const s of docs){
    const box=el("section",null,"source"), url=new URL(s.url);
    const link=el("a",s.id+" · "+url.hostname.replace(/^www\./,"")+" ↗");
    link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";link.title=url.href;
    const label=el("label"), input=el("input");input.type="checkbox";
    const key="views:"+job+":"+s.id+":"+s.checked;
    input.checked=localStorage.getItem(key)==="yes";
    if(input.checked) checked++;
    box.classList.toggle("reviewed",input.checked);
    input.onchange=()=>{localStorage.setItem(key,input.checked?"yes":"no");showSources()};
    label.append(input," Reviewed");
    const row=el("div",null,"row");row.append(el("small",s.checked),label);
    box.append(link,el("p",s.claim),row);list.append(box);
  }
  $("count").textContent=checked+"/"+docs.length;
  document.querySelectorAll(".ref").forEach(b=>b.classList.toggle("selected",b.dataset.ref===filter));
}
$("all").onclick=()=>{filter=null;showSources()};
function render(){
  const d=pack.doc, total=d.scenes.map(s=>s.voice).join(" ").trim().split(/\s+/).length;
  $("title").textContent=d.titles[0]; $("kind").textContent=job?"Review draft":"Sample episode";
  $("stats").textContent=total.toLocaleString()+" words · "+Math.round(total/140)+" min · "+d.scenes.length+" chapters";
  $("pages").replaceChildren();
  for(const name of ["script","visuals","package"]) $(name).classList.toggle("active",tab===name);
  let words=0;
  const sections=tab==="package"?[["Alternative title",d.titles[1]],["Thumbnail",d.thumbnail],["Description",d.description]]:d.scenes;
  sections.forEach((s,i)=>{
    const sec=el("section",null,"scene");
    if(tab==="package")sec.append(el("h2",s[0]),el("p",s[1]));
    else{
      const time=Math.round(words*60/140);
      words+=s.voice.trim().split(/\s+/).length;
      sec.append(el("small","CHAPTER "+String(i+1).padStart(2,"0")+"   /   "+Math.floor(time/60)+":"+String(time%60).padStart(2,"0")),
        el("h2",s.chapter),el("p",tab==="script"?s.voice:s.visual));
      for(const id of s.refs){
        const a=button(id+" · "+new URL(d.sources.find(r=>r.id===id).url).hostname,()=>{
          filter=filter===id?null:id;showSources();
          if(innerWidth<=850)document.querySelector("aside").scrollIntoView();
        },"ref");a.dataset.ref=id;sec.append(a);
      }
    }
    $("pages").append(sec);
  });
  showSources();
}
for(const name of ["script","visuals","package"]) $(name).onclick=()=>{tab=name;filter=null;render()};
$("copy").onclick=async()=>{
  try{
    await navigator.clipboard.writeText(pack.doc.scenes.map(s=>s.voice).join("\n\n"));
    $("copy").textContent="Copied";setTimeout(()=>$("copy").textContent="Copy script",1600);
  }catch{notice("Clipboard unavailable. Use Export to save the full script.")}
};
$("download").onclick=()=>{
  const a=el("a");a.href=URL.createObjectURL(new Blob([pack.markdown],{type:"text/markdown"}));
  a.download="views-"+(job||"sample")+".md";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
async function generate(topic,confirmed=false){
  if(pending)return;
  $("modal").close();pending=true;$("generate").disabled=true;
  $("topic").disabled=true;$("generate").textContent="Working…";
  notice("Searching tech coverage and writing your draft. Your previous script remains available below.");
  try{
    const result=await api("write",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({topic,approved:true,free_project_confirmed:confirmed})});
    pack=result;job=result.id;tab="script";filter=null;render();
    notice(desk.temporary?"Export this draft now. Temporary drafts can disappear when Render sleeps or restarts.":"Saved to My drafts. Check the source links before recording.");
  }catch(e){notice(e.message+" Requests may incur charges even if the draft fails.")}
  finally{
    pending=false;$("generate").disabled=false;$("topic").disabled=false;
    $("generate").textContent="✦  Generate script";
  }
}
$("form").onsubmit=async e=>{
  e.preventDefault();if(pending)return;
  const topic=$("topic").value.trim();
  if(topic.includes("://")||topic.length<4||/AIza[\w-]{20,}|sk-[\w-]{12,}|AQ\.[\w-]{15,}/.test(topic)){notice("Enter a public idea without credentials.");return}
  await status();
  if(!desk.configured){settings();return}
  if(desk.temporary&&!desk.busy&&desk.remaining){
    const label=el("label"), check=el("input");
    check.type="checkbox";
    const go=button("Approve & generate",()=>generate(topic,check.checked),"primary");
    go.disabled=true;check.onchange=()=>go.disabled=!check.checked;
    label.append(check," I verified that billing is disabled for this Gemini project.");
    modal("Generate one draft?",el("p",topic),el("p","Keywords go to Hacker News search. Two Gemini requests read articles and write your script. This app cannot check your billing status."),
      el("p","Export your work immediately. Render can erase drafts and reset the usage counter when it sleeps or restarts."),label,go);
    return;
  }
  if(desk.busy||!desk.remaining){notice(desk.busy?"One draft is already running.":"Monthly local limit reached.");return}
  modal("Generate one draft?",el("p",topic),el("p","Search terms go to Hacker News search. Gemini 3.5 Flash-Lite reads up to six public articles and writes your script in two requests. Retrieved content counts toward token usage. Paid accounts may incur charges. No automatic retries."),
    el("p",desk.remaining+" attempts left this month. This app cannot enforce a card limit across your API account."),
    button("Approve & generate",()=>generate(topic),"primary"));
};
async function start(){
  await status();
  await load(desk.history[0]?.id||0);
  notice(desk.temporary?"Temporary storage · Export each draft before Render sleeps or restarts.":"");
}
function login(){
  const host=el("input"),pwd=el("input"),msg=el("p");
  host.type="url";host.placeholder="https://your-service.onrender.com";
  host.value=apiBase||localStorage.getItem("views-host")||"";
  host.readOnly=!!window.VIEWS_API;
  pwd.type="password";pwd.placeholder="Studio password";pwd.autocomplete="current-password";
  const connect=button("Connect",async()=>{
    const url=host.value.trim().replace(/\/$/,"");
    if(!/^https:\/\/[a-z0-9-]+\.onrender\.com$/.test(url)||pwd.value.length<24||/^(AIza|AQ\.|sk-)/.test(pwd.value)||!/^[ -~]+$/.test(pwd.value)){
      msg.textContent="Enter your Render URL and studio password.";return;
    }
    apiBase=url;auth="Basic "+btoa("owner:"+pwd.value);
    pwd.value="";connect.disabled=true;msg.textContent="Connecting to Render…";
    try{await start();localStorage.setItem("views-host",url);$("modal").close()}
    catch(e){auth="";msg.textContent=e.message.includes("password")?e.message:"Cannot connect. Check the Render service and FRONTEND_ORIGIN."}
    finally{connect.disabled=false}
  },"primary");
  pwd.onkeydown=e=>{if(e.key==="Enter")connect.click()};
  modal("Connect your studio",el("p","Use your Render service URL and STUDIO_PASSWORD. Never enter your Gemini key here."),host,pwd,msg,connect);
}
if(window.VIEWS_API!==""||location.hostname!=="127.0.0.1"){
  $("state").textContent="Connect";
  $("key").onclick=()=>desk?settings():login();
  $("modal").onclose=()=>{if(!desk)login()};
  login();
}else start().catch(()=>notice("Unable to reach the local server."));
