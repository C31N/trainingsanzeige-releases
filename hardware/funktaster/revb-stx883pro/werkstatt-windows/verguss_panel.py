"""Read-only GUI for validated potting comparison; no USB/device commands."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import threading,queue,json,datetime,os,tempfile
from verguss_vergleich import analyze,compare,load_setup
BLUE='#0077c7'; DARK='#102b49'; MUTED='#50657d'; GREEN='#198851'; RED='#b45309'
def summarize_text(result):
    rows=[]
    for phase in ('before','after'):
        data=result.get(phase)
        if not data:continue
        label='Vorher' if phase=='before' else 'Nachher'
        rows.append(f"{label}: {data['decoded_presses']}/{data['expected_presses']} Drücke, {data['complete_presses']} vollständig, ADC-Clipping max. {100*data['clip_max']:.2f} %")
        if data.get('other_crc_frames',0):
            ids=', '.join(str(i) for i in data['other_ids'])
            rows.append(f'{label}: Fremd-ID(s) {ids}; {data["other_crc_frames"]} fremde CRC-Telegramme. Einzelmessung wiederholen.')
    if result.get('valid_for_comparison') and result.get('change_db') is not None:
        return f"Relative Änderung: {result['change_db']:+.2f} dB",rows,True
    reasons=result.get('reasons') or result.get('before',{}).get('quality_failures') or [result.get('reason','Messdaten nicht vollständig')]
    tr={'not all planned presses decoded exactly once':'Nicht alle geplanten Drücke wurden vollständig erkannt.',
        'fewer than 10 planned presses':'Mindestens zehn Drücke erforderlich.',
        'not every decoded press has four repeats':'Nicht jeder Druck enthält vier Wiederholungen.',
        'ADC clipping in decoded burst':'ADC-Übersteuerung erkannt.',
        'signal too near idle noise floor':'Signal liegt zu nah am Rauschen.'}
    rows.extend('• '+tr.get(x,x) for x in reasons)
    return 'Keine belastbare dB-Aussage',rows,False
def write_report(target,result):
    dest=Path(target).resolve()
    body=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)
    fd,tmp=tempfile.mkstemp(prefix='.verguss-',suffix='.tmp',dir=dest.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            f.write(body);f.flush();os.fsync(f.fileno())
        # Publish only a complete file and do not replace an existing report.
        os.link(tmp,dest)
    finally:
        Path(tmp).unlink(missing_ok=True)
class VergussPanel:
    def __init__(self,parent,root):
        self.parent=parent;self.root=root;self.busy=False;self.results=queue.Queue();self.result=None;self.inputs=[]
        box=ttk.Frame(parent,style='Card.TFrame',padding=13);box.pack(fill='x',pady=(0,8))
        ttk.Label(box,text='Vergussvergleich · Vorher / Nachher',style='Heading.TLabel').pack(anchor='w')
        ttk.Label(box,text='Gleicher Buzzer, gleicher Abstand und feste Ausrichtung. Nur importierte IQ-Messdaten.',style='Card.TLabel',wraplength=790).pack(anchor='w',pady=(4,9))
        grid=ttk.Frame(box,style='Card.TFrame');grid.pack(fill='x');grid.columnconfigure(1,weight=1)
        self.before=tk.StringVar();self.after=tk.StringVar();self.setup=tk.StringVar()
        for i,(label,var,kind) in enumerate((('Vorher-IQ',self.before,'iq'),('Nachher-IQ (optional)',self.after,'iq'),('Aufbau-JSON',self.setup,'json'))):
            ttk.Label(grid,text=label,style='Card.TLabel').grid(row=i,column=0,sticky='w',padx=(0,10),pady=4)
            e=ttk.Entry(grid,textvariable=var);e.grid(row=i,column=1,sticky='ew',pady=4)
            b=ttk.Button(grid,text='Auswählen…',command=lambda v=var,k=kind:self.choose(v,k));b.grid(row=i,column=2,padx=(8,0),pady=4)
            self.inputs.extend((e,b));var.trace_add('write',lambda *_:self.invalidate())
        row=ttk.Frame(box,style='Card.TFrame');row.pack(fill='x',pady=(9,0))
        self.ident=tk.StringVar(value='2');self.presses=tk.StringVar(value='10')
        ttk.Label(row,text='Buzzer-ID',style='Card.TLabel').pack(side='left')
        ids=ttk.Spinbox(row,from_=1,to=255,textvariable=self.ident,width=5);ids.pack(side='left',padx=(5,14));self.inputs.append(ids)
        ttk.Label(row,text='Drücke je Aufnahme',style='Card.TLabel').pack(side='left')
        count=ttk.Spinbox(row,from_=10,to=1000,textvariable=self.presses,width=5);count.pack(side='left',padx=5);self.inputs.append(count)
        self.ident.trace_add('write',lambda *_:self.invalidate());self.presses.trace_add('write',lambda *_:self.invalidate())
        self.run_button=ttk.Button(row,text='IQ-Daten prüfen',style='Blue.TButton',command=self.start);self.run_button.pack(side='right',padx=(5,0))
        self.save_button=ttk.Button(row,text='Prüfbericht speichern',state='disabled',command=self.save);self.save_button.pack(side='right',padx=5)
        out=ttk.Frame(parent,style='Card.TFrame',padding=13);out.pack(fill='both',expand=True)
        self.status=tk.StringVar(value='Noch keine Messung geladen.')
        self.title=ttk.Label(out,textvariable=self.status,style='Heading.TLabel',foreground=BLUE);self.title.pack(anchor='w')
        self.details=tk.Text(out,height=8,wrap='word',font=('Segoe UI',11),bg='#f7fbff',fg=DARK,relief='flat',padx=8,pady=8,state='disabled')
        self.details.pack(fill='both',expand=True,pady=(8,4))
        ttk.Label(out,text='Relative Empfangsleistung, keine dBm-, EIRP- oder Reichweitenangabe.',style='Card.TLabel',foreground=MUTED,wraplength=790).pack(anchor='w')
    def choose(self,var,kind):
        fn=filedialog.askopenfilename(parent=self.root,filetypes=[('IQ-Aufnahme','*.iq *.bin *.raw') if kind=='iq' else ('Aufbau-JSON','*.json'),('Alle Dateien','*.*')])
        if fn:var.set(fn)
    def invalidate(self):
        if not self.busy:
            self.result=None;self.save_button.configure(state='disabled');self.status.set('Eingaben geändert – bitte prüfen.')
            self.set_details([])
    def set_details(self,lines):
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('end','\n'.join(lines));self.details.configure(state='disabled')
    def validate(self):
        ident=int(self.ident.get());count=int(self.presses.get())
        if not 1<=ident<=255 or not 10<=count<=1000:raise ValueError('ID 1–255 und Drücke 10–1000 wählen.')
        before=Path(self.before.get())
        if not self.before.get().strip() or not before.is_file():raise ValueError('Gültige Vorher-IQ auswählen.')
        after=Path(self.after.get()) if self.after.get().strip() else None
        setup=Path(self.setup.get()) if self.setup.get().strip() else None
        if after and (not after.is_file() or after.resolve()==before.resolve()):raise ValueError('Zweite, unterschiedliche IQ-Datei auswählen.')
        if after and (not setup or not setup.is_file()):raise ValueError('Für einen Vergleich ist die ausgefüllte Aufbau-JSON erforderlich.')
        config=load_setup(setup) if after else None
        return ident,count,before,after,config
    def start(self):
        if self.busy:return
        try:args=self.validate()
        except (ValueError,OSError) as exc:messagebox.showerror('Vergussvergleich',str(exc),parent=self.root);return
        self.result=None;self.save_button.configure(state='disabled');self.busy=True
        for w in self.inputs:w.configure(state='disabled')
        self.run_button.configure(state='disabled');self.status.set('IQ-Dateien werden ausgewertet …');self.set_details([])
        threading.Thread(target=self.worker,args=args,daemon=True).start();self.root.after(100,self.poll)
    def worker(self,ident,count,before,after,config):
        try:
            a=analyze(before,ident,count)
            result=compare(a,analyze(after,ident,count),config) if after else {'kind':'single-capture quality check','before':a,'valid_for_comparison':False,'change_db':None,'reason':'Nachher-Aufnahme fehlt – kein Vergleich.'}
            self.results.put(('ok',result))
        except Exception as exc:self.results.put(('error',str(exc)))
    def poll(self):
        try:k,v=self.results.get_nowait()
        except queue.Empty:self.root.after(100,self.poll);return
        self.busy=False
        for w in self.inputs:w.configure(state='normal')
        self.run_button.configure(state='normal')
        if k=='ok':
            self.result=v;caption,rows,valid=summarize_text(v);self.status.set(caption);self.title.configure(foreground=GREEN if valid else RED);self.set_details(rows);self.save_button.configure(state='normal')
        else:
            self.result=None;self.status.set('Auswertung fehlgeschlagen');self.title.configure(foreground=RED);self.set_details([v]);self.save_button.configure(state='disabled')
    def save(self):
        if self.busy or self.result is None:return
        target=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json',initialfile='Vergussvergleich-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json',filetypes=[('Prüfbericht','*.json')])
        if target:
            try:
                # Create a new complete report; never overwrite existing proof.
                write_report(target,self.result)
            except (OSError,ValueError) as exc:messagebox.showerror('Prüfbericht',str(exc),parent=self.root)
