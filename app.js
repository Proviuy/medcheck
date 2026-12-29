"use strict";
const VERSION = "1.9.0";
const KEY = "medcheck-progress-v1";
const BY_ID = new Map(SUBJECTS.map(s => [s.id, s]));
const sum = ids => [...ids].reduce((a,i)=>a+(BY_ID.get(i)?.credits||0),0);
const REQUIRED = sum(BY_ID.keys()), TOTAL = REQUIRED + 60;
const $ = id => document.getElementById(id);
const esc = str => String(str).replace(/[&<>"']/g, x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
const milestones = [["Llegar a cuarto año",SUBJECTS.slice(0,14)],["Llegar al internado",SUBJECTS.slice(0,24)],["Terminar la carrera",SUBJECTS]];
let state = {approved:[], extras:[]};
let saveError = "";
try {
  const saved = localStorage.getItem(KEY);
  if(saved){
    const parsed=JSON.parse(saved);
    state.approved = [...new Set((Array.isArray(parsed.approved)?parsed.approved:[]).filter(i=>BY_ID.has(i)))];
    state.extras = (Array.isArray(parsed.extras)?parsed.extras:[]).filter(x=>x && typeof x.name==="string" && ["Optativa","Electiva"].includes(x.kind) && Number.isSafeInteger(x.credits) && x.credits>0 && typeof x.id==="string");
  }
} catch {saveError="No se pudo leer el almacenamiento local.";}
function persist(next){
  try{localStorage.setItem(KEY,JSON.stringify(next));state=next;saveError="";render();return true;}
  catch{saveError="No se pudo guardar. Revisá el almacenamiento del navegador.";render();return false;}
}
function approved(){return new Set(state.approved);}
function eligible(s,a){return s.all_of.every(i=>a.has(i))&&(!s.any_of.length||s.any_of.some(i=>a.has(i)));}
function extraTotals(){
  const opt=state.extras.filter(x=>x.kind==="Optativa").reduce((a,x)=>a+x.credits,0);
  const elec=state.extras.filter(x=>x.kind==="Electiva").reduce((a,x)=>a+x.credits,0);
  const missing=Math.max(0,60-opt-elec,Math.max(0,15-opt)+Math.max(0,10-elec));
  return {opt,elec,missing,counted:60-missing};
}
function previewRow(x,manage=false){
  return '<div class="extra-row"><div><strong>'+esc(x.name)+'</strong><small>'+esc(x.kind)+'</small></div>'+ (manage?'<div class="extra-actions"><b>+'+x.credits+' cr.</b><button type="button" class="secondary" data-edit="'+esc(x.id)+'">Editar</button><button type="button" class="wine" data-delete="'+esc(x.id)+'">Eliminar</button></div>':'<b>+'+x.credits+' cr.</b>')+'</div>';
}
function render(){
  const a=approved(), {opt,elec,missing,counted}=extraTotals(), earned=sum(a)+counted;
  $("subject-count").textContent=a.size+" de "+SUBJECTS.length+" aprobadas";
  $("credits").textContent=earned+" / "+TOTAL;
  $("percent").textContent=(earned/TOTAL*100).toLocaleString("es-UY",{maximumFractionDigits:1})+" %";
  $("progress-fill").style.width=earned/TOTAL*100+"%";
  $("progress-fill").parentElement.setAttribute("aria-valuenow",earned);
  $("save-status").textContent=saveError||"✓ Progreso guardado en este dispositivo";
  $("extra-total").textContent=(opt+elec)+"/60 cr.";
  $("extra-preview").innerHTML=state.extras.length?state.extras.map(x=>previewRow(x)).join(""):'<p class="empty">Todavía no agregaste materias.</p>';
  $("goals").innerHTML=milestones.map(([name,list],index)=>{
    const pending=list.filter(s=>!a.has(s.id)),cr=sum(pending.map(s=>s.id)), extra=index===2?missing:0;
    let status=cr?"Faltan "+cr+" cr. · "+pending.length+(pending.length===1?" materia":" materias"):"";
    if(extra)status=(cr?"Faltan "+cr+" cr. obligatorios y ":"Faltan ")+extra+" complementarios";
    return '<div class="milestone"><strong>'+name+'</strong><p class="'+(!cr&&!extra?'achieved':'')+'">'+(status||"✓ Objetivo alcanzado")+'</p></div>';
  }).join("");
  let html="",y=0,t="";
  for(const s of SUBJECTS){
    if(s.year!==y){
      y=s.year;t="";
      const ys=SUBJECTS.filter(x=>x.year===y), done=ys.filter(x=>a.has(x.id));
      html+='<div class="year-title"><strong>'+["","Primer","Segundo","Tercer","Cuarto","Quinto","Sexto","Séptimo"][y]+' año</strong><span>'+done.length+'/'+ys.length+' · '+sum(done.map(x=>x.id))+'/'+sum(ys.map(x=>x.id))+' cr.</span></div>';
    }
    if(s.term!==t){t=s.term;html+='<div class="term">'+esc(t)+'</div>';}
    const done=a.has(s.id), locked=!done&&!eligible(s,a);
    html+='<article class="course '+(done?"done":locked?"locked":"")+'"><div><div class="course-name">'+esc(s.name)+'</div><div class="course-meta">'+s.credits+' créditos · '+(done?"Aprobada":locked?"Bloqueada":"Habilitada")+'</div></div><button type="button" data-subject="'+s.id+'" class="'+(done?"wine":"")+'">'+(done?"✓ Aprobada":locked?"◉ Previaturas":"○ Aprobar")+'</button></article>';
  }
  $("subjects").innerHTML=html;
}
const dialog=$("popup");
function openPopup(title,subtitle,content,showInfo=false){
  $("extras-info").hidden=!showInfo;
  $("popup-title").textContent=title;
  $("popup-subtitle").textContent=subtitle;
  $("popup-content").innerHTML=content;
  if(!dialog.open)dialog.showModal();
}
function closePopup(){if(dialog.open)dialog.close();}
$("close-popup").addEventListener("click",closePopup);
dialog.addEventListener("click",e=>{if(e.target===dialog){const b=dialog.getBoundingClientRect(); if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)closePopup();}});
function showRequirements(s){
  const a=approved();
  const group=(title,ids)=>ids.length?'<section class="req-group"><h3>'+esc(title)+'</h3>'+ids.map(i=>'<div class="req-row '+(a.has(i)?"done":"pending")+'"><span>'+ (a.has(i)?"✓":"○")+'</span><span class="req-name">'+esc(BY_ID.get(i).name)+'</span></div>').join("")+'</section>':"";
  openPopup("Previaturas",s.name,group("Todas estas materias · "+s.all_of.filter(i=>a.has(i)).length+"/"+s.all_of.length,s.all_of)+group("Al menos una de estas · "+(s.any_of.some(i=>a.has(i))?"cumplida":"pendiente"),s.any_of)+(s.note?'<p class="muted">'+esc(s.note)+'</p>':"")+'<div class="actions"><button class="secondary" data-close>Cerrar</button></div>');
}
function toggle(id){
  const s=BY_ID.get(id),a=approved();
  if(!a.has(id)){
    if(!eligible(s,a)){showRequirements(s);return;}
    a.add(id);persist({...state,approved:[...a]});return;
  }
  const next=new Set(a);next.delete(id);
  let changed=true;
  while(changed){changed=false;for(const i of next){if(!eligible(BY_ID.get(i),next)){next.delete(i);changed=true;}}}
  const related=[...a].filter(i=>i!==id&&!next.has(i));
  if(!related.length){persist({...state,approved:[...next]});return;}
  openPopup("Quitar aprobación",s.name,'<div class="copy"><p>También se quitarán estas aprobaciones por sus previaturas:</p><ul>'+related.map(i=>'<li>'+esc(BY_ID.get(i).name)+'</li>').join("")+'</ul></div><div class="actions"><button class="secondary" data-close>Cancelar</button><button id="confirm-undo">Confirmar</button></div>');
  $("confirm-undo").onclick=()=>{if(persist({...state,approved:[...next]}))closePopup();};
}
$("subjects").addEventListener("click",e=>{const b=e.target.closest("[data-subject]");if(b)toggle(Number(b.dataset.subject));});
function showExtras(editId=null){
  const {opt,elec,missing}=extraTotals();
  const selected=state.extras.find(x=>x.id===editId);
  openPopup("Optativas y electivas","Registrá las materias complementarias que ya aprobaste.",
  '<div class="stats"><div><span>Optativas</span><b>'+opt+'/15 cr.</b></div><div><span>Electivas</span><b>'+elec+'/10 cr.</b></div><div><span>Total</span><b>'+(opt+elec)+'/60 cr.</b></div></div>'+
  '<p class="muted" style="font-size:12px;margin-bottom:10px">'+(missing?'Faltan '+missing+' créditos para cumplir los requisitos complementarios.':'✓ Requisitos complementarios cumplidos.')+'</p>'+
  '<div class="manage-list">'+(state.extras.length?state.extras.map(x=>previewRow(x,true)).join(""):'<p class="empty">No hay materias registradas.</p>')+'</div><div id="delete-confirm"></div>'+
  '<form id="extra-form" class="form"><h3>'+(selected?"Editar materia":"Agregar materia")+'</h3><div class="form-grid"><label>Nombre<input name="name" required maxlength="250" value="'+esc(selected?.name||"")+'" placeholder="Nombre de la materia"></label><label>Tipo<select name="kind"><option>Optativa</option><option '+(selected?.kind==="Electiva"?"selected":"")+'>Electiva</option></select></label><label>Créditos<input name="credits" type="number" min="1" step="1" required value="'+(selected?.credits||"")+'" placeholder="0"></label></div><p class="error" id="extra-error" role="alert"></p><div class="actions"><button type="button" class="secondary" '+(selected?'id="cancel-edit"':'data-close')+'>'+(selected?'Cancelar':'Cerrar')+'</button><button type="submit">'+(selected?'Guardar cambios':'Agregar')+'</button></div></form>',true);
  $("extra-form").onsubmit=e=>{
    e.preventDefault();
    const form=new FormData(e.currentTarget),name=String(form.get("name")).trim(),kind=String(form.get("kind")),credits=Number(form.get("credits"));
    if(!name||!Number.isSafeInteger(credits)||credits<=0||[...state.extras.filter(x=>x.id!==selected?.id),{credits}].reduce((a,x)=>a+x.credits,0)>Number.MAX_SAFE_INTEGER){$("extra-error").textContent="Ingresá un nombre y créditos enteros positivos.";return;}
    const record={id:selected?.id|| (globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2)),name,kind,credits};
    const extras=selected?state.extras.map(x=>x.id===selected.id?record:x):[...state.extras,record];
    if(persist({...state,extras}))showExtras();else $("extra-error").textContent=saveError;
  };
  if(selected){$("cancel-edit").onclick=()=>showExtras();$("extra-form").elements.name.focus();}
  $("popup-content").querySelectorAll("[data-edit]").forEach(b=>b.onclick=()=>showExtras(b.dataset.edit));
  $("popup-content").querySelectorAll("[data-delete]").forEach(b=>b.onclick=()=>{
    const x=state.extras.find(x=>x.id===b.dataset.delete);
    $("delete-confirm").innerHTML='<div class="confirm"><p>¿Eliminar '+esc(x.name)+'?</p><div class="actions"><button class="secondary" id="cancel-delete">Cancelar</button><button class="wine" id="confirm-delete">Eliminar</button></div></div>';
    $("cancel-delete").onclick=()=>{$("delete-confirm").innerHTML="";};
    $("confirm-delete").onclick=()=>{if(persist({...state,extras:state.extras.filter(y=>y.id!==x.id)}))showExtras();else $("extra-error").textContent=saveError;};
  });
}
$("popup-content").addEventListener("click",e=>{if(e.target.closest("[data-close]"))closePopup();});
$("manage-extras").onclick=()=>showExtras();

function localDateName(){
  const d=new Date(),pad=n=>String(n).padStart(2,"0");
  return d.getFullYear()+"-"+pad(d.getMonth()+1)+"-"+pad(d.getDate());
}
function downloadLocal(data,type,filename){
  const blob=new Blob([data],{type}),url=URL.createObjectURL(blob);
  const link=document.createElement("a");link.href=url;link.download=filename;
  document.body.appendChild(link);link.click();link.remove();
  // Keep the URL alive long enough for mobile browsers to open/share the file.
  setTimeout(()=>URL.revokeObjectURL(url),60000);
}
const backupIcons={
  pdf:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h8"/></svg>',
  export:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>',
  import:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3m-5 5 5-5 5 5M4 16v4h16v-4"/></svg>'
};
function showManageProgress(){
  const option=(id,icon,title,description)=>'<button type="button" class="backup-option" id="'+id+'"><span class="backup-icon">'+backupIcons[icon]+'</span><span><strong>'+title+'</strong><small>'+description+'</small></span><span class="arrow" aria-hidden="true">›</span></button>';
  openPopup("Gestionar progreso","Exportá tu informe o trasladá tu avance a otro dispositivo.",
    '<div class="backup-options">'+option("export-pdf","pdf","Exportar informe PDF","Un resumen de tu carrera para guardar, imprimir o compartir.")+
    option("export-backup","export","Exportar copia de seguridad","Guardá tus materias y créditos en un archivo JSON.")+
    option("import-backup","import","Importar progreso","Recuperá el registro desde una copia de MedCheck.")+'</div>'+
    '<input type="file" id="backup-file" accept=".json,application/json" hidden><p class="backup-notice">Tus datos permanecen en tu dispositivo. Para recuperar el progreso, utilizá el archivo JSON, no el PDF.</p>'+
    '<p class="error" id="backup-status" role="status"></p><div class="actions"><button type="button" class="secondary" data-close>Cerrar</button></div>');
  const status=$("backup-status");
  $("export-pdf").onclick=()=>{
    const button=$("export-pdf");button.disabled=true;status.textContent="Generando el informe…";
    try{
      const logo=MedCheckIO.logoBytes();
      const pdf=MedCheckIO.makeReport(SUBJECTS,state,logo);
      downloadLocal(pdf,"application/pdf","MedCheck_informe_"+localDateName()+".pdf");
      status.textContent="✓ Informe preparado.";
    }catch(e){status.textContent="No se pudo generar el informe. Volvé a intentar.";}
    finally{button.disabled=false;}
  };
  $("export-backup").onclick=()=>{
    try{
      const json=JSON.stringify(MedCheckIO.backupData(state),null,2);
      // Never offer a backup that the application itself cannot read.
      MedCheckIO.readBackup(json,SUBJECTS);
      downloadLocal(json,"application/json","MedCheck_respaldo_"+localDateName()+".json");
      status.textContent="✓ Copia de seguridad preparada.";
    }catch(e){status.textContent=e.message||"No se pudo exportar la copia.";}
  };
  $("import-backup").onclick=()=>$("backup-file").click();
  $("backup-file").onchange=async e=>{
    const file=e.target.files?.[0];e.target.value="";
    if(!file)return;
    try{
      if(file.size>MedCheckIO.MAX_BYTES)throw new Error("El archivo es demasiado grande.");
      const next=MedCheckIO.readBackup(await file.text(),SUBJECTS);
      if(dialog.open&&$("backup-status")===status)showImportConfirmation(next);
    }catch(err){status.textContent=err.message||"No se pudo leer la copia.";}
  };
}
function showImportConfirmation(next){
  const totals=next.extras.reduce((a,x)=>a+x.credits,0);
  openPopup("Importar progreso","Revisá la copia antes de reemplazar tu registro actual.",
    '<div class="import-summary"><div><span>Materias aprobadas</span><b>'+next.approved.length+' de '+SUBJECTS.length+'</b></div>'+
    '<div><span>Optativas y electivas</span><b>'+next.extras.length+' materias · '+totals+' cr.</b></div>'+
    '<div><span>Registro actual</span><b>'+state.approved.length+' aprobadas · '+state.extras.length+' complementarias</b></div></div>'+
    '<p class="import-warning"><strong>Al confirmar, se reemplazará el progreso de este dispositivo.</strong> Si querés conservarlo, cancelá y exportá primero una copia de seguridad.</p>'+
    '<p class="error" id="import-error" role="alert"></p><div class="actions"><button class="secondary" id="cancel-import">Cancelar</button><button class="wine" id="confirm-import">Reemplazar progreso</button></div>');
  $("cancel-import").onclick=showManageProgress;
  $("confirm-import").onclick=()=>{
    if(persist(next)){showManageProgress();$("backup-status").textContent="✓ Progreso importado correctamente.";}
    else $("import-error").textContent=saveError;
  };
}
$("manage-progress").onclick=showManageProgress;

$("progress-info").onclick=()=>openPopup("Créditos de la carrera","Así se calcula tu progreso total.",
  '<div class="credit-breakdown"><div><span>Materias obligatorias</span><b>741 cr.</b></div><div><span>Optativas y electivas</span><b>+ 60 cr.</b></div><div class="credit-total"><strong>Total para el título</strong><b>801 cr.</b></div></div>'+
  '<div class="copy"><p>Las 25 materias obligatorias del plan aportan 741 créditos. Para obtener el título, se requieren también 60 créditos en materias optativas y electivas validadas por la Facultad.</p><p>Dentro de esos 60 créditos, el mínimo es de <strong class="minimum-highlight">15 créditos en optativas</strong> y <strong class="minimum-highlight">10 créditos en electivas</strong>. Los restantes 35 se pueden distribuir entre ambas categorías.</p></div>'+
  '<div class="actions"><button class="secondary" data-close>Cerrar</button></div>');
const resolutionPopup=$("resolution-popup");
$("extras-info").onclick=()=>{if(!resolutionPopup.open)resolutionPopup.showModal();};
function closeResolution(){if(resolutionPopup.open)resolutionPopup.close();}
$("close-resolution").onclick=closeResolution;
$("back-to-extras").onclick=closeResolution;
resolutionPopup.addEventListener("click",e=>{
  if(e.target===resolutionPopup){
    const b=resolutionPopup.getBoundingClientRect();
    if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)closeResolution();
  }
});
$("information").onclick=()=>openPopup("Información","MedCheck · Versión "+VERSION,'<div class="copy"><p>Una aplicación personal creada para llevar un registro del avance en Medicina de la Udelar.</p><p>Tu progreso se guarda en este navegador. No hay cuentas, servidores de progreso ni envío de datos personales. Podés exportar e importar una copia de seguridad desde Gestionar progreso. Si borrás los datos del sitio sin una copia, tu avance puede perderse o no estar disponible.</p><p>La barra incluye 741 créditos obligatorios y hasta 60 complementarios (801 en total), respetando los mínimos de 15 optativos y 10 electivos. El registro es orientativo: confirmá las previaturas con Bedelía.</p><p><a href="https://www.fmed.edu.uy/gestion/bedelia/dr-en-medicina/sistema-de-previaturas" target="_blank" rel="noopener">Sistema de previaturas de FMed</a></p><p><a href="https://github.com/Proviuy/medcheck" target="_blank" rel="noopener">Repositorio y versión para PC</a></p><p>Sin fines de lucro · <a href="https://www.instagram.com/provi.uy/" target="_blank" rel="noopener">@provi.uy</a></p></div>');
$("updates").onclick=()=>openPopup("Actualizaciones","Historial de versiones",'<div class="copy"><h3>1.9.0 · 28/12/2026</h3><p>Exportación de informes PDF, copias de seguridad JSON e importación compatible entre la versión web y Python.</p><h3>1.8.3 · 28/12/2026</h3><p>Corregimos la posición de los iconos de información y la actualización de estilos al recargar.</p><h3>1.8.2 · 28/12/2026</h3><p>Información sobre los 801 créditos y resolución de optativas y electivas con mínimos resaltados.</p><h3>1.8.1 · 28/12/2026</h3><p>Nombres completos de años y semestres.</p><h3>1.8.0 · 28/12/2026</h3><p>Versión web instalable, progreso total de 801 créditos, lista de complementarias, edición y previaturas con aprobaciones tachadas. Popups centrados con fondo desenfocado.</p><h3>1.7.1 · 28/12/2026</h3><p>Popup integrado para registrar optativas y electivas.</p><h3>1.7.0 · 28/12/2026</h3><p>Registro de optativas y electivas con mínimos y guardado local.</p><h3>1.0.0 · 28/12/2026</h3><p>Primera versión del plan, previaturas y progreso local.</p></div>');
render();
if("serviceWorker" in navigator && location.protocol!=="file:")navigator.serviceWorker.register("./sw.js",{updateViaCache:"none"}).catch(()=>{});

