"use strict";
/* Portable JSON backups and local vector PDF generation. No external service or library. */
const MedCheckIO = (() => {
  const FORMAT="medcheck-progress", MAX_BYTES=2000000, MAX_EXTRAS=3000;
  const W=595.28,H=841.89,WINE="#720026",INK="#382D30",MUTE="#82646D",LIGHT="#FFF8F5",SOFT="#F8ECE8",LINE="#E3C9C9",CORAL="#FF7F51";
  const backupData=(state)=>({format:FORMAT,version:1,exportedAt:new Date().toISOString(),
    approved:[...state.approved].sort((a,b)=>a-b),extras:state.extras.map(({name,kind,credits})=>({name,kind,credits}))});
  function readBackup(raw,subjects){
    if(new TextEncoder().encode(raw).length>MAX_BYTES)throw new Error("El archivo es demasiado grande.");
    let data;try{data=JSON.parse(raw.replace(/^\uFEFF/,""));}catch{throw new Error("El archivo no es un JSON válido.");}
    if(!data||typeof data!=="object"||data.format!==FORMAT||data.version!==1)throw new Error("Este archivo no es una copia compatible de MedCheck.");
    const {approved,extras}=data, ids=new Set(subjects.map(s=>s.id));
    if(!Array.isArray(approved)||approved.some(i=>!Number.isSafeInteger(i)||!ids.has(i))||new Set(approved).size!==approved.length)throw new Error("La copia contiene materias obligatorias inválidas.");
    if(!Array.isArray(extras)||extras.length>MAX_EXTRAS)throw new Error("La copia contiene un listado de materias complementarias inválido.");
    let total=0;
    const records=extras.map((x,i)=>{
      if(!x||typeof x.name!=="string"||!x.name.trim()||[...x.name.trim()].length>250||!["Optativa","Electiva"].includes(x.kind)||!Number.isSafeInteger(x.credits)||x.credits<=0)throw new Error("Hay una materia complementaria con nombre, tipo o créditos inválidos.");
      total+=x.credits;if(!Number.isSafeInteger(total))throw new Error("El total de créditos de la copia es demasiado grande.");
      return {id:"backup-"+i,name:x.name.trim(),kind:x.kind,credits:x.credits};
    });
    return {approved:[...approved],extras:records};
  }
  const n=v=>Number(v.toFixed(3)).toString(), rgb=c=>[1,3,5].map(i=>n(parseInt(c.slice(i,i+2),16)/255)).join(" ");
  const WIDTH_REGULAR=[556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,333,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584,350,556,350,222,556,333,1000,556,556,333,1000,667,333,1000,350,611,350,350,222,222,333,333,350,556,1000,333,1000,500,333,944,350,500,667,278,333,556,556,556,556,260,556,333,737,370,556,584,333,737,333,400,584,333,333,333,556,537,278,333,333,365,556,834,834,834,611,667,667,667,667,667,667,1000,722,667,667,667,667,278,278,278,278,722,722,778,778,778,778,778,584,778,722,722,722,722,667,667,611,556,556,556,556,556,556,889,500,556,556,556,556,278,278,278,278,556,556,556,556,556,556,556,584,611,556,556,556,556,500,556,500],WIDTH_BOLD=[556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,556,278,333,474,556,556,889,722,238,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,333,333,584,584,584,611,975,722,722,722,722,667,611,778,722,278,556,722,611,833,722,778,667,778,722,667,611,722,667,944,667,667,611,333,278,333,584,556,333,556,611,556,611,556,333,611,611,278,278,556,278,889,611,611,611,611,389,556,333,611,556,778,556,556,500,389,280,389,584,350,556,350,278,556,500,1000,556,556,333,1000,667,333,1000,350,611,350,350,278,278,500,500,350,556,1000,333,1000,556,333,944,350,500,667,278,333,556,556,556,556,280,556,333,737,370,556,584,333,737,333,400,584,333,333,333,611,556,278,333,333,365,556,834,834,834,611,722,722,722,722,722,722,1000,722,667,667,667,667,278,278,278,278,722,722,778,778,778,778,778,584,778,722,722,722,722,667,667,611,556,556,556,556,556,556,889,556,556,556,556,556,278,278,278,278,611,611,611,611,611,611,611,584,611,611,611,611,611,556,611,556];
  const special="€\u0000‚ƒ„…†‡ˆ‰Š‹Œ\u0000Ž\u0000\u0000‘’“”•–—˜™š›œ\u0000žŸ";
  const cp=value=>Array.from(String(value).replace(/[\r\n]/g," "),ch=>{
    const k=ch.codePointAt(0); if(k>=32&&k<=126||k>=160&&k<=255)return k;
    const i=special.indexOf(ch);return i>=0&&ch!=="\u0000"?128+i:63;
  });
  const measure=(value,size,bold=false)=>cp(value).reduce((s,b)=>s+(bold?WIDTH_BOLD:WIDTH_REGULAR)[b],0)*size/1000;
  function wrap(value,limit,size,bold=false){
    const lines=[];let line="";
    for(let word of String(value).trim().split(/\s+/)){
      while(measure(word,size,bold)>limit){
        if(line){lines.push(line);line="";}
        const chars=[...word];let i=1;
        while(i<chars.length&&measure(chars.slice(0,i+1).join(""),size,bold)<=limit)i++;
        lines.push(chars.slice(0,i).join(""));word=chars.slice(i).join("");
      }
      if(!word)continue;
      const attempt=(line+" "+word).trim();
      if(line&&measure(attempt,size,bold)>limit){lines.push(line);line=word;}else line=attempt;
    }
    if(line)lines.push(line);return lines.length?lines:[""];
  }
  class Page{
    constructor(){this.commands=[];}
    add(s){this.commands.push(s);}
    text(x,y,value,size=11,bold=false,color=INK,align="left"){
      if(align==="right")x-=measure(value,size,bold);
      else if(align==="center")x-=measure(value,size,bold)/2;
      const hex=cp(value).map(b=>b.toString(16).padStart(2,"0")).join("");
      this.add(`BT /F${bold?2:1} ${n(size)} Tf ${rgb(color)} rg 1 0 0 1 ${n(x)} ${n(H-y-size*.81)} Tm <${hex}> Tj ET`);
    }
    rect(x,y,w,h,color,r=0,border=null){
      const top=H-y,bottom=H-y-h;r=Math.min(r,w/2,h/2);let path;
      if(!r)path=[x,bottom,w,h].map(n).join(" ")+" re";
      else{
        const q=.5522847498*r,a=x,b=x+w,t=top,c=bottom;
        const points=[[a+r,t,"m"],[b-r,t,"l"],[b-r+q,t,b,t-r+q,b,t-r,"c"],[b,c+r,"l"],[b,c+r-q,b-r+q,c,b-r,c,"c"],[a+r,c,"l"],[a+r-q,c,a,c+r-q,a,c+r,"c"],[a,t-r,"l"],[a,t-r+q,a+r-q,t,a+r,t,"c"]];
        path=points.map(p=>p.slice(0,-1).map(n).join(" ")+" "+p.at(-1)).join(" ")+" h";
      }
      this.add("q "+rgb(color)+" rg "+(border?rgb(border)+" RG .7 w ":"")+path+(border?" B Q":" f Q"));
    }
    line(x1,y1,x2,y2,color=LINE,width=.7){this.add(`q ${rgb(color)} RG ${n(width)} w ${n(x1)} ${n(H-y1)} m ${n(x2)} ${n(H-y2)} l S Q`);}
    image(x,y,w,h){this.add(`q ${n(w)} 0 0 ${n(h)} ${n(x)} ${n(H-y-h)} cm /Logo Do Q`);}
    bar(x,y,w,h,fraction){this.rect(x,y,w,h,"#E8D7D5",h/2);if(fraction>0)this.rect(x,y,Math.min(w,Math.max(h,w*fraction)),h,WINE,h/2);}
    tick(x,y){this.line(x,y+4,x+3,y+7,WINE,1.4);this.line(x+3,y+7,x+8.5,y,WINE,1.4);}
  }
  const enc=s=>new TextEncoder().encode(s);
  function concat(parts){
    const out=new Uint8Array(parts.reduce((s,a)=>s+a.length,0));let p=0;
    for(const a of parts){out.set(a,p);p+=a.length;}return out;
  }
  function assemble(pages,logo){
    const objs=[null,enc("<< /Type /Catalog /Pages 2 0 R >>"),null,
      enc("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"),
      enc("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")];
    const stream=(data,meta="")=>concat([enc(`<< /Length ${data.length} ${meta} >>\nstream\n`),data,enc("\nendstream")]);
    objs.push(stream(logo,"/Type /XObject /Subtype /Image /Width 144 /Height 144 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode"));
    const refs=[];
    for(const page of pages){
      const id=objs.length;refs.push(id+" 0 R");
      objs.push(enc(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${W} ${H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> /XObject << /Logo 5 0 R >> >> /Contents ${id+1} 0 R >>`));
      objs.push(stream(enc(page.commands.join("\n"))));
    }
    objs[2]=enc(`<< /Type /Pages /Count ${pages.length} /Kids [${refs.join(" ")}] >>`);
    const parts=[enc("%PDF-1.4\n"),Uint8Array.from([37,226,227,207,211,10])], offsets=[0];let length=parts.reduce((s,a)=>s+a.length,0);
    for(let i=1;i<objs.length;i++){
      offsets.push(length);const obj=concat([enc(i+" 0 obj\n"),objs[i],enc("\nendobj\n")]);parts.push(obj);length+=obj.length;
    }
    parts.push(enc(`xref\n0 ${offsets.length}\n0000000000 65535 f \n`+offsets.slice(1).map(p=>String(p).padStart(10,"0")+" 00000 n \n").join("")+`trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${length}\n%%EOF\n`));
    return concat(parts);
  }
  function makeReport(subjects,state,logo,date=new Date().toLocaleDateString("es-UY",{day:"2-digit",month:"2-digit",year:"numeric"})){
    const approved=new Set(state.approved),done=subjects.filter(s=>approved.has(s.id)),extras=state.extras;
    const sum=rows=>rows.reduce((a,x)=>a+x.credits,0),mandatory=sum(done);
    const opt=sum(extras.filter(x=>x.kind==="Optativa")),elec=sum(extras.filter(x=>x.kind==="Electiva"));
    const missing=Math.max(0,60-opt-elec,Math.max(0,15-opt)+Math.max(0,10-elec)),total=mandatory+60-missing;
    const x=34,w=W-68,cw=(w-11)/2,rx=x+268,rw=W-x-rx,pages=[];
    function header(title="INFORME PERSONAL"){
      const p=new Page();pages.push(p);p.rect(0,0,W,89,WINE);p.image(32,22,45,45);
      p.text(88,21,"MedCheck",24,true,"#FFF5F2");
      p.text(89,50,"Medicina · Universidad de la República",10.5,false,"#FFD9CE");
      p.text(W-32,27,title,10.5,true,"#FFF5F2","right");p.text(W-32,47,date,10.5,false,"#FFD9CE","right");
      return p;
    }
    const p=header();
    p.text(x,108,"Mi progreso",26,true,WINE);p.text(x,139,"Registro académico personal · Plan de Medicina",11,false,MUTE);
    p.rect(x,164,w,119,LIGHT,12,LINE);p.text(x+14,176,"Créditos totales",10,true,MUTE);
    p.text(x+14,190,`${total} / 801`,30,true,WINE);p.text(W-x-14,197,(total/801*100).toFixed(1).replace(".",",")+" %",23,true,WINE,"right");
    const bx=x+15,bw=w-30;p.bar(bx,229,bw,9,total/801);p.text(bx,246,"0",8.3,false,MUTE);
    for(const [cr,label] of [[265,"Cuarto año"],[595,"Internado"],[801,"Título"]]){
      const pos=bx+bw*cr/801,align=cr===801?"right":"center";if(cr!==801)p.line(pos,226,pos,243,CORAL,1.2);
      p.text(pos,245,label,9,true,INK,align);p.text(pos,257,cr+" cr.",8.7,false,MUTE,align);
    }
    p.text(bx,270,"Cuarto año e internado requieren las previaturas y los créditos obligatorios correspondientes.",8,false,MUTE);
    for(const [xpos,label,val,sub,frac] of [[x,"Materias obligatorias",mandatory+" / 741 cr.",done.length+" de 25 aprobadas",mandatory/741],[x+cw+11,"Optativas y electivas",(opt+elec)+" / 60 cr.",missing?"Faltan "+missing+" créditos":"Requisitos cumplidos",Math.min(1,(opt+elec)/60)]]){
      p.rect(xpos,294,cw,71,SOFT,9);p.text(xpos+13,305,label,10,true,MUTE);p.text(xpos+13,320,val,19,true,WINE);p.text(xpos+13,344,sub,9.8);p.bar(xpos+135,350,cw-148,5,frac);
    }
    p.text(x,387,"Avance por año",15,true,WINE);p.text(rx,387,"Materias aprobadas",15,true,WINE);p.line(x,411,x+250,411);p.line(rx,411,rx+rw,411);
    ["Primer","Segundo","Tercer","Cuarto","Quinto","Sexto","Séptimo"].forEach((year,j)=>{
      const rows=subjects.filter(s=>s.year===j+1),cr=sum(rows),earned=sum(rows.filter(s=>approved.has(s.id))),y=422+j*24;
      p.text(x,y,year+" año",9.8,true);p.bar(x+91,y+3,77,6,cr?earned/cr:0);p.text(x+250,y,`${earned}/${cr} cr.`,9.3,false,MUTE,"right");
      if(j<6)p.line(x,y+19,x+250,y+19,"#F1E4E2",.5);
    });
    let y=421,di=0;
    for(const s of done){
      const lines=wrap(s.name,rw-50,9.3),hh=Math.max(24,11*lines.length+8);if(y+hh>573)break;
      p.tick(rx+1,y+2);lines.forEach((v,j)=>p.text(rx+15,y+11*j,v,9.3));p.text(rx+rw,y,s.credits+" cr.",9.5,true,WINE,"right");p.line(rx,y+hh-4,rx+rw,y+hh-4,"#F1E4E2",.5);y+=hh;di++;
    }
    if(!done.length)p.text(rx,421,"Todavía no hay materias aprobadas.",9.3,false,MUTE);
    else if(di<done.length)p.text(rx,578,`+ ${done.length-di} materias en la página siguiente`,9.1,true,WINE);
    p.text(x,603,"Optativas y electivas",15,true,WINE);p.text(W-x,606,(opt+elec)+" de 60 cr.",12,true,WINE,"right");
    for(const [xpos,label,val,rest,frac] of [[x,"Optativas",opt+" / 15 cr.",opt<15?"Mínimo: faltan "+(15-opt):"Mínimo cumplido",Math.min(1,opt/15)],[x+cw+11,"Electivas",elec+" / 10 cr.",elec<10?"Mínimo: faltan "+(10-elec):"Mínimo cumplido",Math.min(1,elec/10)]]){
      p.rect(xpos,626,cw,73,LIGHT,9,LINE);p.text(xpos+12,636,label,10,true,MUTE);p.text(xpos+12,650,val,19,true,WINE);p.text(xpos+12,674,rest,10);p.bar(xpos+129,681,cw-141,5,frac);
    }
    p.text(x,711,"Materias complementarias registradas",10.7,true,MUTE);
    let ei=0;y=731;
    for(const e of extras){
      const lines=wrap(e.name,325,10.5),hh=Math.max(21,12*lines.length+6);if(y+hh>773)break;
      lines.forEach((v,j)=>p.text(x+2,y+12*j,v,10.5));p.text(375,y,e.kind,10,false,MUTE);p.text(W-x-1,y,"+"+e.credits+" cr.",10.5,true,WINE,"right");p.line(x,y+hh-5,W-x,y+hh-5,"#EBDAD8",.6);y+=hh;ei++;
    }
    if(!extras.length)p.text(x,731,"Todavía no hay materias complementarias registradas.",10,false,MUTE);
    else if(ei<extras.length)p.text(x,774,`+ ${extras.length-ei} materias en el detalle`,9.1,true,WINE);
    function detail(title,rows){
      if(!rows.length)return;let page=header("DETALLE DE PROGRESO");page.text(x,109,title,23,true,WINE);let y=156;
      for(const [name,kind,credits] of rows){
        const lines=wrap(name,350,11),hh=Math.max(28,lines.length*13+11);
        if(y+hh>777){page=header("DETALLE DE PROGRESO");page.text(x,109,title,23,true,WINE);y=156;}
        lines.forEach((v,j)=>page.text(x,y+13*j,v,11));page.text(400,y,kind,10,false,MUTE);page.text(W-x,y,credits+" cr.",11,true,WINE,"right");page.line(x,y+hh-5,W-x,y+hh-5);y+=hh;
      }
    }
    detail("Materias aprobadas (continuación)",done.slice(di).map(s=>[s.name,"Año "+s.year,s.credits]));
    detail("Optativas y electivas (continuación)",extras.slice(ei).map(e=>[e.name,e.kind,e.credits]));
    pages.forEach((page,i)=>{page.line(x,789,W-x,789);page.text(x,799,"Generado con MedCheck · proviuy.github.io/medcheck/",9.1,true,WINE);page.text(x,814,"Informe orientativo. No sustituye la escolaridad oficial de Bedelía.",8.6,false,MUTE);page.text(W-x,814,`${i+1} / ${pages.length}`,8.6,false,MUTE,"right");});
    return assemble(pages,logo);
  }
  const logoBytes=()=>Uint8Array.from(atob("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"),c=>c.charCodeAt(0));
  return {MAX_BYTES,backupData,readBackup,makeReport,logoBytes};
})();
if(typeof module!=="undefined"&&module.exports) module.exports=MedCheckIO;
