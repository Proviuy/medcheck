"""Portable backups and vector PDF reports for MedCheck (standard library only)."""
from __future__ import annotations
import json
import math
from datetime import datetime
from pathlib import Path

FORMAT = "medcheck-progress"
MAX_BYTES = 2_000_000
MAX_EXTRAS = 3000
MAX_CREDITS = 9_007_199_254_740_991
W, H = 595.28, 841.89
WINE, INK, MUTE, LIGHT, SOFT, LINE, CORAL = "#720026", "#382D30", "#82646D", "#FFF8F5", "#F8ECE8", "#E3C9C9", "#FF7F51"


def backup_data(approved, extras):
    return {"format": FORMAT, "version": 1, "exportedAt": datetime.now().astimezone().isoformat(),
            "approved": sorted(approved),
            "extras": [{"name": n, "kind": t, "credits": c} for _, n, t, c in extras]}


def read_backup(raw, subjects):
    if len(raw) > MAX_BYTES:
        raise ValueError("El archivo es demasiado grande.")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError) as exc:
        raise ValueError("El archivo no es un JSON válido.") from exc
    if not isinstance(data, dict) or data.get("format") != FORMAT or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Este archivo no es una copia compatible de MedCheck.")
    approved, extras = data.get("approved"), data.get("extras")
    ids = {s.id for s in subjects}
    if not isinstance(approved, list) or any(type(i) is not int or i not in ids for i in approved) or len(set(approved)) != len(approved):
        raise ValueError("La copia contiene materias obligatorias inválidas.")
    if not isinstance(extras, list) or len(extras) > MAX_EXTRAS:
        raise ValueError("La copia contiene un listado de materias complementarias inválido.")
    result = []
    total = 0
    for x in extras:
        if not isinstance(x, dict):
            raise ValueError("Hay una materia complementaria inválida.")
        n, k, c = x.get("name"), x.get("kind"), x.get("credits")
        if not isinstance(n, str) or not n.strip() or len(n.strip()) > 250 or k not in ("Optativa", "Electiva") or type(c) is not int or not 0 < c <= MAX_CREDITS:
            raise ValueError("Hay una materia complementaria con nombre, tipo o créditos inválidos.")
        total += c
        if total > MAX_CREDITS:
            raise ValueError("El total de créditos de la copia es demasiado grande.")
        result.append((n.strip(), k, c))
    return set(approved), result


def _number(value): return f"{value:.3f}".rstrip("0").rstrip(".") or "0"
def _rgb(color): return " ".join(_number(int(color[i:i+2], 16)/255) for i in (1, 3, 5))
def _text_bytes(value): return str(value).replace("\r", " ").replace("\n", " ").encode("cp1252", "replace")
def _measure(text, size, bold=False):
    # Helvetica standard widths, conservatively sized to keep long names within their column.
    widths = _WIDTH_BOLD if bold else _WIDTH_REGULAR
    return sum(widths[b] for b in _text_bytes(text)) * size / 1000


def _wrap(value, limit, size, bold=False):
    lines, line = [], ""
    for word in str(value).split():
        while _measure(word, size, bold) > limit:
            if line:
                lines.append(line); line = ""
            i = 1
            while i < len(word) and _measure(word[:i+1], size, bold) <= limit:
                i += 1
            lines.append(word[:i]); word = word[i:]
        if not word:
            continue
        attempt = (line + " " + word).strip()
        if line and _measure(attempt, size, bold) > limit:
            lines.append(line); line = word
        else:
            line = attempt
    if line: lines.append(line)
    return lines or [""]


class _Page:
    def __init__(self): self.commands = []
    def add(self, s): self.commands.append(s)
    def text(self, x, y, value, size=11, bold=False, color=INK, align="left"):
        if align == "right": x -= _measure(value, size, bold)
        elif align == "center": x -= _measure(value, size, bold)/2
        self.add(f"BT /F{'2' if bold else '1'} {_number(size)} Tf {_rgb(color)} rg 1 0 0 1 {_number(x)} {_number(H-y-size*.81)} Tm <{_text_bytes(value).hex().upper()}> Tj ET")
    def rect(self, x, y, w, h, color, r=0, border=None):
        top, bottom = H-y, H-y-h
        r = min(r, w/2, h/2)
        if not r:
            path = f"{_number(x)} {_number(bottom)} {_number(w)} {_number(h)} re"
        else:
            q = .5522847498*r; a=x; b=x+w; t=top; c=bottom
            points=[(a+r,t,"m"),(b-r,t,"l"),(b-r+q,t,b,t-r+q,b,t-r,"c"),(b,c+r,"l"),(b,c+r-q,b-r+q,c,b-r,c,"c"),(a+r,c,"l"),(a+r-q,c,a,c+r-q,a,c+r,"c"),(a,t-r,"l"),(a,t-r+q,a+r-q,t,a+r,t,"c")]
            path=" ".join(" ".join(_number(v) for v in p[:-1])+" "+p[-1] for p in points)+" h"
        self.add(f"q {_rgb(color)} rg "+(f"{_rgb(border)} RG .7 w " if border else "")+path+(" B Q" if border else " f Q"))
    def line(self, x1,y1,x2,y2,color=LINE,width=.7):
        self.add(f"q {_rgb(color)} RG {_number(width)} w {_number(x1)} {_number(H-y1)} m {_number(x2)} {_number(H-y2)} l S Q")
    def image(self,x,y,w,h):
        self.add(f"q {_number(w)} 0 0 {_number(h)} {_number(x)} {_number(H-y-h)} cm /Logo Do Q")
    def bar(self,x,y,w,h,fraction):
        self.rect(x,y,w,h,"#E8D7D5",h/2)
        if fraction>0:self.rect(x,y,min(w,max(h,w*fraction)),h,WINE,h/2)
    def tick(self,x,y):
        self.line(x,y+4,x+3,y+7,WINE,1.4);self.line(x+3,y+7,x+8.5,y,WINE,1.4)


def _assemble(pages, logo):
    objects=[None, b"<< /Type /Catalog /Pages 2 0 R >>", None,
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    def stream(data, meta=""):
        return f"<< /Length {len(data)} {meta} >>\nstream\n".encode()+data+b"\nendstream"
    objects.append(stream(logo,"/Type /XObject /Subtype /Image /Width 144 /Height 144 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode"))
    refs=[]
    for page in pages:
        page_num=len(objects); content_num=page_num+1; refs.append(f"{page_num} 0 R")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> /XObject << /Logo 5 0 R >> >> /Contents {content_num} 0 R >>".encode())
        objects.append(stream("\n".join(page.commands).encode("ascii")))
    objects[2]=f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(refs)}] >>".encode()
    output=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets=[0]
    for i,obj in enumerate(objects[1:],1):
        offsets.append(len(output));output.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    start=len(output)
    output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for pos in offsets[1:]:output.extend(f"{pos:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(output)


def make_report(subjects, approved, extras, logo_path, date=None):
    date=date or datetime.now().strftime("%d/%m/%Y")
    done=[s for s in subjects if s.id in approved]
    mandatory=sum(s.credits for s in done)
    opt=sum(c for _,n,t,c in extras if t=="Optativa")
    elec=sum(c for _,n,t,c in extras if t=="Electiva")
    missing=max(0,60-opt-elec,max(0,15-opt)+max(0,10-elec))
    total=mandatory+60-missing
    x=34; w=W-68; cw=(w-11)/2; rx=x+268; rw=W-x-rx
    pages=[]
    def header(title="INFORME PERSONAL"):
        p=_Page();pages.append(p);p.rect(0,0,W,89,WINE);p.image(32,22,45,45)
        p.text(88,21,"MedCheck",24,True,"#FFF5F2")
        p.text(89,50,"Medicina · Universidad de la República",10.5,False,"#FFD9CE")
        p.text(W-32,27,title,10.5,True,"#FFF5F2","right")
        p.text(W-32,47,date,10.5,False,"#FFD9CE","right")
        return p
    p=header()
    p.text(x,108,"Mi progreso",26,True,WINE);p.text(x,139,"Registro académico personal · Plan de Medicina",11,False,MUTE)
    p.rect(x,164,w,119,LIGHT,12,LINE);p.text(x+14,176,"Créditos totales",10,True,MUTE)
    p.text(x+14,190,f"{total} / 801",30,True,WINE)
    p.text(W-x-14,197,f"{total/801*100:.1f} %".replace(".",","),23,True,WINE,"right")
    bx=x+15;bw=w-30;p.bar(bx,229,bw,9,total/801)
    p.text(bx,246,"0",8.3,False,MUTE)
    for cr,label in ((265,"Cuarto año"),(595,"Internado"),(801,"Título")):
        pos=bx+bw*cr/801;align="right" if cr==801 else "center"
        if cr!=801:p.line(pos,226,pos,243,CORAL,1.2)
        p.text(pos,245,label,9,True,INK,align);p.text(pos,257,f"{cr} cr.",8.7,False,MUTE,align)
    p.text(bx,270,"Cuarto año e internado requieren las previaturas y los créditos obligatorios correspondientes.",8,False,MUTE)
    for xpos,label,val,sub,frac in [(x,"Materias obligatorias",f"{mandatory} / 741 cr.",f"{len(done)} de 25 aprobadas",mandatory/741),(x+cw+11,"Optativas y electivas",f"{opt+elec} / 60 cr.",f"Faltan {missing} créditos" if missing else "Requisitos cumplidos",min(1,(opt+elec)/60))]:
        p.rect(xpos,294,cw,71,SOFT,9);p.text(xpos+13,305,label,10,True,MUTE)
        p.text(xpos+13,320,val,19,True,WINE);p.text(xpos+13,344,sub,9.8)
        p.bar(xpos+135,350,cw-148,5,frac)
    p.text(x,387,"Avance por año",15,True,WINE);p.text(rx,387,"Materias aprobadas",15,True,WINE)
    p.line(x,411,x+250,411);p.line(rx,411,rx+rw,411)
    for i,year in enumerate(("Primer","Segundo","Tercer","Cuarto","Quinto","Sexto","Séptimo"),1):
        rows=[s for s in subjects if s.year==i];cr=sum(s.credits for s in rows);earned=sum(s.credits for s in rows if s.id in approved);y=422+(i-1)*24
        p.text(x,y,year+" año",9.8,True);p.bar(x+91,y+3,77,6,earned/cr if cr else 0)
        p.text(x+250,y,f"{earned}/{cr} cr.",9.3,False,MUTE,"right")
        if i<7:p.line(x,y+19,x+250,y+19,"#F1E4E2",.5)
    y=421;di=0
    for s in done:
        lines=_wrap(s.name,rw-50,9.3);hh=max(24,11*len(lines)+8)
        if y+hh>573:break
        p.tick(rx+1,y+2)
        for j,v in enumerate(lines):p.text(rx+15,y+11*j,v,9.3)
        p.text(rx+rw,y,f"{s.credits} cr.",9.5,True,WINE,"right"); p.line(rx,y+hh-4,rx+rw,y+hh-4,"#F1E4E2",.5)
        y+=hh;di+=1
    if not done:p.text(rx,421,"Todavía no hay materias aprobadas.",9.3,False,MUTE)
    elif di<len(done):p.text(rx,578,f"+ {len(done)-di} materias en la página siguiente",9.1,True,WINE)
    p.text(x,603,"Optativas y electivas",15,True,WINE);p.text(W-x,606,f"{opt+elec} de 60 cr.",12,True,WINE,"right")
    for xpos,label,val,rest,frac in [(x,"Optativas",f"{opt} / 15 cr.",f"Mínimo: faltan {max(0,15-opt)}" if opt<15 else "Mínimo cumplido",min(1,opt/15)),(x+cw+11,"Electivas",f"{elec} / 10 cr.",f"Mínimo: faltan {max(0,10-elec)}" if elec<10 else "Mínimo cumplido",min(1,elec/10))]:
        p.rect(xpos,626,cw,73,LIGHT,9,LINE);p.text(xpos+12,636,label,10,True,MUTE)
        p.text(xpos+12,650,val,19,True,WINE);p.text(xpos+12,674,rest,10);p.bar(xpos+129,681,cw-141,5,frac)
    p.text(x,711,"Materias complementarias registradas",10.7,True,MUTE)
    ei=0;y=731
    for _,n,k,c in extras:
        lines=_wrap(n,325,10.5);hh=max(21,12*len(lines)+6)
        if y+hh>773:break
        for j,v in enumerate(lines):p.text(x+2,y+12*j,v,10.5)
        p.text(375,y,k,10,False,MUTE);p.text(W-x-1,y,f"+{c} cr.",10.5,True,WINE,"right")
        p.line(x,y+hh-5,W-x,y+hh-5,"#EBDAD8",.6);y+=hh;ei+=1
    if not extras:p.text(x,731,"Todavía no hay materias complementarias registradas.",10,False,MUTE)
    elif ei<len(extras):p.text(x,774,f"+ {len(extras)-ei} materias en el detalle",9.1,True,WINE)
    def detail(title,rows):
        if not rows:return
        page=header("DETALLE DE PROGRESO");page.text(x,109,title,23,True,WINE); y=156
        for n,k,c in rows:
            lines=_wrap(n,350,11);hh=max(28,len(lines)*13+11)
            if y+hh>777:page=header("DETALLE DE PROGRESO");page.text(x,109,title,23,True,WINE);y=156
            for j,v in enumerate(lines):page.text(x,y+13*j,v,11)
            page.text(400,y,k,10,False,MUTE);page.text(W-x,y,f"{c} cr.",11,True,WINE,"right");page.line(x,y+hh-5,W-x,y+hh-5);y+=hh
    detail("Materias aprobadas (continuación)",[(s.name,f"Año {s.year}",s.credits) for s in done[di:]])
    detail("Optativas y electivas (continuación)",[(n,k,c) for _,n,k,c in extras[ei:]])
    for i,page in enumerate(pages,1):
        page.line(x,789,W-x,789);page.text(x,799,"Generado con MedCheck · proviuy.github.io/medcheck/",9.1,True,WINE)
        page.text(x,814,"Informe orientativo. No sustituye la escolaridad oficial de Bedelía.",8.6,False,MUTE)
        page.text(W-x,814,f"{i} / {len(pages)}",8.6,False,MUTE,"right")
    return _assemble(pages,Path(logo_path).read_bytes())

_WIDTH_REGULAR = [556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584, 350, 556, 350, 222, 556, 333, 1000, 556, 556, 333, 1000, 667, 333, 1000, 350, 611, 350, 350, 222, 222, 333, 333, 350, 556, 1000, 333, 1000, 500, 333, 944, 350, 500, 667, 278, 333, 556, 556, 556, 556, 260, 556, 333, 737, 370, 556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 556, 537, 278, 333, 333, 365, 556, 834, 834, 834, 611, 667, 667, 667, 667, 667, 667, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722, 778, 778, 778, 778, 778, 584, 778, 722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 500, 556, 556, 556, 556, 278, 278, 278, 278, 556, 556, 556, 556, 556, 556, 556, 584, 611, 556, 556, 556, 556, 500, 556, 500]

_WIDTH_BOLD = [556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584, 350, 556, 350, 278, 556, 500, 1000, 556, 556, 333, 1000, 667, 333, 1000, 350, 611, 350, 350, 278, 278, 500, 500, 350, 556, 1000, 333, 1000, 556, 333, 944, 350, 500, 667, 278, 333, 556, 556, 556, 556, 280, 556, 333, 737, 370, 556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 611, 556, 278, 333, 333, 365, 556, 834, 834, 834, 611, 722, 722, 722, 722, 722, 722, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722, 778, 778, 778, 778, 778, 584, 778, 722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 556, 556, 556, 556, 556, 278, 278, 278, 278, 611, 611, 611, 611, 611, 611, 611, 584, 611, 611, 611, 611, 611, 556, 611, 556]
