"""Printable PDF for a manual Buzzer acceptance; it never grants release."""
from html import escape
from pathlib import Path
import json,os,tempfile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,KeepTogether
from reportlab.graphics.shapes import Drawing,Line,Rect,String,PolyLine,Circle
from signal_history import color_for,lane_groups
from evidence import slot_summary
BLUE='#076caa';DARK='#102b49';GRAY='#eaf3fa';MUTED='#50657d'
COLORS={1:'#6f42c1',2:'#0875c1',3:'#e56e12',4:'#1b8c5b',5:'#c52e50',6:'#77543a',7:'#748100',8:'#207a80',9:'#505aa6'}
def chart(history,frames,ids=None):
    w,h=495,205
    d=Drawing(w,h);d.add(Rect(0,0,w,h,fillColor=colors.HexColor('#f7fbff'),strokeColor=colors.HexColor('#d7e5ef')))
    a,b=history.bounds()
    if b<=a:
        d.add(String(w/2,h/2,'Keine Funkaufnahme in dieser Sitzung vorhanden.',textAnchor='middle',fontName='Helvetica',fontSize=9,fillColor=colors.HexColor(MUTED)))
        return d
    if ids is None:
        groups=lane_groups(int(f[1]) for f in frames if a<=f[0]<=b and 1<=f[1]<=255)
        if len(groups)>1:raise ValueError('Use chart_groups for more than nine sender IDs')
        ids=groups[0]
    x0=42;x1=w-13;top=h-14;bottom=22;lane=10
    base=bottom+len(ids)*lane+12
    def x(t):return x0+(t-a)/(b-a)*(x1-x0)
    for v in (0,10,20,30,40):
        y=base+(top-base)*v/40
        d.add(Line(x0,y,x1,y,strokeColor=colors.HexColor('#dce8f1')))
        d.add(String(x0-5,y-3,str(v),textAnchor='end',fontName='Helvetica',fontSize=7,fillColor=colors.HexColor(MUTED)))
    d.add(String(5,h-10,'dB rel.',fontName='Helvetica',fontSize=7,fillColor=colors.HexColor(MUTED)))
    for j in range(6):
        t=a+(b-a)*j/5;xx=x(t)
        d.add(Line(xx,bottom,xx,top,strokeColor=colors.HexColor('#dce8f1')))
        d.add(String(xx,8,f'{t:.2f} s',fontName='Helvetica',fontSize=7,textAnchor='middle',fillColor=colors.HexColor(MUTED)))
    pts=[]
    def flush():
        if len(pts)>=4:d.add(PolyLine(pts.copy(),strokeColor=colors.HexColor(BLUE),strokeWidth=.75))
        elif len(pts)==2:d.add(Circle(pts[0],pts[1],1,fillColor=colors.HexColor(BLUE),strokeColor=None))
        pts.clear()
    for i,v in enumerate(history.peaks(a,b,int(x1-x0))):
        if v is None:flush();continue
        pts.extend([x0+i,base+(top-base)*max(0,min(40,v))/40])
    flush()
    for j,i in enumerate(ids):
        y=base-11-j*lane
        d.add(String(x0-4,y-2,f'ID {i}',fontName='Helvetica',fontSize=7.5,textAnchor='end',fillColor=colors.HexColor(color_for(i))))
        d.add(Line(x0,y-1,x1,y-1,strokeColor=colors.HexColor('#dce8f1')))
    for t,i,event,rep in frames:
        if i not in ids or not a<=t<=b:continue
        yy=base-11-ids.index(i)*lane;xx=x(t)
        d.add(Line(xx,yy-3,xx,yy+4,strokeColor=colors.HexColor(color_for(i)),strokeWidth=1.5))
    return d
def chart_groups(history,frames):
    a,b=history.bounds()
    groups=lane_groups(int(f[1]) for f in frames if a<=f[0]<=b and 1<=f[1]<=255)
    return [(ids,chart(history,frames,ids)) for ids in groups]
def _publish_new_report(output,writer):
    """Render into an owned sibling file; publish only a complete new report."""
    output=Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f'Protokoll existiert bereits: {output.name}')
    fd,name=tempfile.mkstemp(prefix='.abnahme-',suffix='.tmp',dir=output.parent)
    os.close(fd)
    staged=Path(name)
    try:
        writer(staged)
        # Windows rename refuses an existing destination, including a file
        # that appeared during rendering. On POSIX a hard link gives the
        # same atomic no-clobber publication in the very same directory.
        if os.name=='nt':
            os.rename(staged,output)
        else:
            os.link(staged,output)
        return output
    finally:
        staged.unlink(missing_ok=True)

def write_json_report(output,result):
    return _publish_new_report(output,lambda staged:staged.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8'))

def make_report(output,result,history,frames,logo):
    return _publish_new_report(output,lambda staged:_render_report(staged,result,history,frames,logo))

def _render_report(output,result,history,frames,logo):
    output=Path(output)
    doc=SimpleDocTemplate(str(output),pagesize=A4,leftMargin=40,rightMargin=40,topMargin=35,bottomMargin=38,title='Buzzer-Abnahmeprotokoll')
    st=getSampleStyleSheet()
    st.add(ParagraphStyle(name='BTitle',fontName='Helvetica-Bold',fontSize=22,leading=25,textColor=colors.white))
    st.add(ParagraphStyle(name='BSub',fontName='Helvetica',fontSize=10,leading=14,textColor=colors.white))
    st.add(ParagraphStyle(name='BSection',fontName='Helvetica-Bold',fontSize=12,leading=15,textColor=colors.HexColor(BLUE),spaceBefore=7,spaceAfter=5))
    st.add(ParagraphStyle(name='BText',fontName='Helvetica',fontSize=9,leading=12,textColor=colors.HexColor(DARK)))
    st.add(ParagraphStyle(name='BSmall',fontName='Helvetica',fontSize=8,leading=10,textColor=colors.HexColor(MUTED)))
    def p(value,style='BText'):return Paragraph(escape(str(value)).replace('\n','<br/>'),st[style])
    header=Table([[Image(str(logo),width=42,height=42),[p('WASSERFREUNDE DALUM','BSub'),p('Buzzer-Abnahmeprotokoll','BTitle')]]],colWidths=[55,460])
    header.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor(BLUE)),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9)]))
    ev=result.get('automatic_evidence',{})
    count=sum(ev.get(k,{}).get('status')=='BELEGT' for k in ('U1','U4','RF'))
    story=[header,Spacer(1,8),p(f"Buzzer-ID {result['id']:02d}  |  Platine {result['revision']}  |  {result['created'][:19].replace('T',' ')}"),
        p(f'{count}/3 dokumentierte Nachweisbereiche'),p('Keine automatische Betriebs- oder Fertigungsfreigabe.','BSmall')]
    def table(data,widths,repeat_header=False):
        t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1 if repeat_header else 0)
        t.setStyle(TableStyle([('ROWBACKGROUNDS',(0,0),(-1,-1),[colors.HexColor('#f1f7fc'),colors.white]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5)]))
        return t
    story.append(p('AUTOMATISCHE NACHWEISE','BSection'))
    rows=[]
    for k,label in [('U1','UPDI · U1'),('U4','DIAMEX · U4'),('RF','Funkprüfung')]:
        o=ev.get(k,{})
        rows.append([p(label),p(o.get('status','OFFEN')),p(o.get('detail','Kein Nachweis'))])
    story.append(table(rows,[100,85,310]))
    story.append(p('Nicht automatisch prüfbar: Spannung, Strom, Temperatur, Hallenempfänger, Reichweite und physische Zeitgenauigkeit.','BSmall'))
    plan_ids=ev.get('slot_plan',{}).get('ids',[])
    if plan_ids:story.append(p(slot_summary(plan_ids),'BSmall'))
    cap=result.get('live_capture') or {}
    state={'complete':'vollständig ausgewertet','running':'läuft','stopped':'gestoppt','failed':'fehlgeschlagen'}.get(cap.get('state'),'keine Sitzung')
    story.extend([p('FUNKPRÜFUNG – Herkunft und Signalverlauf','BSection'),
        p(f"Quelle: {cap.get('source') or cap.get('mode') or 'keine'} | Status: {state}",'BSmall')])
    summary=result.get('live_rx',{});observed=[(i,x) for i,x in summary.items() if x.get('events')]
    if observed:
        story.append(table([[p('ID'),p('Drücke'),p('Telegramme'),p('Vollständig 4/4')]]+[[p(i),p(d['events']),p(f"{d['frames']}/{d['expected_frames']}"),p(d['complete_events'])] for i,d in observed],[60,100,150,185],repeat_header=True))
    groups=chart_groups(history,frames)
    for index,(ids,drawing) in enumerate(groups,1):
        title=f'Sender-Spuren {index}/{len(groups)}' if len(groups)>1 else 'Sender-Spuren'
        story.append(KeepTogether([p(title,'BSection'),drawing,p('Pegel relativ zum Rauschboden. Farbspuren: CRC-geprüfte Telegramme pro ID. Max. 120 s Verlauf. Keine kalibrierte HF-Leistungs- oder Kontaktzeitmessung.','BSmall')]))
    story.extend([p('NACHWEISGRENZEN','BSection'),p('Die Auswertung gilt für die ausgewählte ID und gespeicherte Prüfsitzung. Eine reale Hallenabnahme bleibt separat erforderlich.'),Spacer(1,5)])
    def footer(c,doc):
        c.setStrokeColor(colors.HexColor('#d7e5ef'));c.line(40,30,555,30)
        c.setFont('Helvetica',8);c.setFillColor(colors.HexColor(MUTED));c.drawString(40,18,f"Wasserfreunde Dalum | Buzzer-Werkstatt | ID {result['id']:02d} | {result['revision']} | {result['created'][:19].replace('T',' ')}");c.drawRightString(555,18,f'Seite {doc.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return output

