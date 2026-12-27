"""Read-only graphical timeline diagnosis, separate from RF acceptance."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import datetime,threading,queue
from collision_timing import diagnose_files
from verguss_panel import write_report
DARK='#102b49';BLUE='#0077c7';WHITE='#ffffff';MUTED='#50657d';WARN='#ad4b21'
class CollisionPanel:
    def __init__(self,parent,root,is_blocked=lambda:False,on_busy=lambda _:None):
        self.parent=parent;self.root=root;self.is_blocked=is_blocked;self.on_busy=on_busy;self.busy=False;self.result=None;self.references=();self.joint=None;self.messages=queue.Queue();self.rows=[]
        box=ttk.Frame(parent,style='Card.TFrame',padding=12);box.pack(fill='x',pady=(0,8))
        ttk.Label(box,text='Zeitfenster · Gleichzeitige Drücke',style='Heading.TLabel').pack(anchor='w')
        ttk.Label(box,text='Einzelaufnahmen (mindestens drei vollständige Drücke je ID) und gemeinsame IQ-Aufnahme auswählen. Nur Empfangsdaten, keine Gerätezugriffe.',style='Card.TLabel',wraplength=790).pack(anchor='w',pady=(4,6))
        self.ref_text=tk.StringVar(value='Keine Einzelaufnahmen gewählt');self.joint_text=tk.StringVar(value='Keine gemeinsame Aufnahme gewählt')
        line=ttk.Frame(box,style='Card.TFrame');line.pack(fill='x',pady=3);self.ref_button=ttk.Button(line,text='Einzelaufnahmen wählen …',command=self.choose_references);self.ref_button.pack(side='left');ttk.Label(line,textvariable=self.ref_text,style='Card.TLabel',wraplength=515).pack(side='left',padx=8)
        line=ttk.Frame(box,style='Card.TFrame');line.pack(fill='x',pady=3);self.joint_button=ttk.Button(line,text='Gemeinsame Aufnahme …',command=self.choose_joint);self.joint_button.pack(side='left');ttk.Label(line,textvariable=self.joint_text,style='Card.TLabel',wraplength=515).pack(side='left',padx=8)
        line=ttk.Frame(box,style='Card.TFrame');line.pack(fill='x',pady=6);self.run_button=ttk.Button(line,text='Zeitfenster auswerten',style='Blue.TButton',command=self.start,state='disabled');self.run_button.pack(side='left');self.save_button=ttk.Button(line,text='Modellnachweis speichern',command=self.save,state='disabled');self.save_button.pack(side='left',padx=7)
        self.status=tk.StringVar(value='Aufnahmen auswählen');ttk.Label(box,textvariable=self.status,style='Card.TLabel',wraplength=790).pack(anchor='w',pady=(0,5))
        body=ttk.Frame(parent,style='Card.TFrame',padding=10);body.pack(fill='both',expand=True)
        holder=ttk.Frame(body,style='Card.TFrame');holder.pack(fill='x');self.table=ttk.Treeview(holder,columns=('id','event','rep','end','overlap'),show='headings',height=4)
        for name,title,width in [('id','ID',45),('event','Ereignis',75),('rep','Repeat',65),('end','Ende modelliert (s)',142),('overlap','Zeitüberschneidung (Modell)',310)]:
            self.table.heading(name,text=title);self.table.column(name,width=width,minwidth=38,stretch=name=='overlap')
        scroll=ttk.Scrollbar(holder,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.table.pack(side='left',fill='both',expand=True);self.table.bind('<<TreeviewSelect>>',lambda _:self.draw())
        self.canvas=tk.Canvas(body,height=145,bg=WHITE,highlightthickness=0);self.canvas.pack(fill='both',expand=True,pady=(5,0));self.canvas.bind('<Configure>',lambda _:self.draw())
        ttk.Label(body,text='Modellierte Zeitfenster sind kein CRC-Nachweis für fehlende Pakete. Keine Aussage über die reale Verlustquote.',style='Card.TLabel',wraplength=790).pack(anchor='w')
    def invalidate(self):
        self.result=None;self.rows=[];self.save_button.configure(state='disabled');self.table.delete(*self.table.get_children());self.draw();self.status.set('Aufnahmen ausgewählt' if self.references and self.joint else 'Aufnahmen auswählen');self.run_button.configure(state='normal' if self.references and self.joint and not self.busy else 'disabled')
    def choose_references(self):
        if self.busy:return
        paths=filedialog.askopenfilenames(parent=self.root,title='Einzelaufnahmen auswählen',filetypes=[('HackRF IQ','*.iq *.bin')]);
        if not paths:return
        if len(paths)>9:return messagebox.showwarning('Zeitfenster','Maximal neun Einzelaufnahmen.',parent=self.root)
        self.references=tuple(paths);self.ref_text.set(f'{len(paths)} Einzelaufnahme(n)');self.invalidate()
    def choose_joint(self):
        if self.busy:return
        path=filedialog.askopenfilename(parent=self.root,title='Gemeinsame Aufnahme auswählen',filetypes=[('HackRF IQ','*.iq *.bin')]);
        if not path:return
        self.joint=path;self.joint_text.set(Path(path).name);self.invalidate()
    def start(self):
        if self.busy or not self.references or not self.joint:return
        if self.is_blocked():return messagebox.showwarning('Zeitfenster','Bitte laufende Prüfung oder Programmierung zuerst beenden.',parent=self.root)
        self.invalidate();self.busy=True;self.on_busy(True);self.status.set('IQ-Dateien werden lesend hashiert und decodiert …');self.run_button.configure(state='disabled');self.ref_button.configure(state='disabled');self.joint_button.configure(state='disabled');refs=self.references;joint=self.joint
        def work():
            try:self.messages.put(('ok',diagnose_files(refs,joint)))
            except Exception as e:self.messages.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start();self.root.after(70,self.poll)
    def poll(self):
        try:kind,data=self.messages.get_nowait()
        except queue.Empty:
            if self.busy:self.root.after(70,self.poll)
            return
        self.busy=False;self.on_busy(False);self.ref_button.configure(state='normal');self.joint_button.configure(state='normal');self.run_button.configure(state='normal')
        if kind!='ok':self.result=None;self.rows=[];self.status.set('Auswertung fehlgeschlagen: '+data);self.save_button.configure(state='disabled');return
        self.result=data;self.rows=data['missing_repeat_windows'];self.table.delete(*self.table.get_children());self.status.set(f"{len(self.rows)} modellierte Zeitfenster · {data['overlap_candidates']} mögliche Überschneidungen · {len(data['unresolved'])} ungeklärte Gruppen/Fälle.")
        for idx,r in enumerate(self.rows[:1000]):
            overlap=', '.join(f"ID {h['id']} / R{h['repeat']} ({h['estimated_overlap_ms']:.1f} ms)" for h in r['overlaps']) or 'Keine modellierte Überschneidung';self.table.insert('', 'end',iid=str(idx),values=(r['id'],r['event'],r['repeat'],f"{r['expected_end_s']:.4f}",overlap))
        if len(self.rows)>1000:self.status.set(self.status.get()+' Erste 1.000 dargestellt; JSON enthält alle.')
        if self.rows:self.table.selection_set('0')
        self.draw();self.save_button.configure(state='normal')
    def draw(self):
        c=self.canvas;c.delete('all');w=max(1,c.winfo_width());h=max(1,c.winfo_height());selected=self.table.selection()
        if not selected or not self.rows:c.create_text(12,12,anchor='nw',text='Keine modellierte Wiederholung ausgewählt.',fill=MUTED,font=('Segoe UI',10));return
        r=self.rows[int(selected[0])];expected=r['expected_end_s'];others=r['overlaps'];ends=[h['other_crc_end_s'] for h in others];start=min([expected]+ends)-.030;stop=max([expected]+ends)+.006;left=96;right=max(left+20,w-18);scale=(right-left)/max(stop-start,.001);x=lambda t:left+(t-start)*scale
        c.create_text(9,24,anchor='w',text=f"ID {r['id']} R{r['repeat']}",fill=DARK,font=('Segoe UI',10,'bold'));c.create_text(9,69,anchor='w',text='CRC-Empfang',fill=DARK,font=('Segoe UI',10,'bold'))
        lo=x(expected-.025);hi=x(expected);c.create_rectangle(lo,12,hi,35,fill='#fff0e8',outline='#bb4630',dash=(4,2),width=2);c.create_text((lo+hi)/2,23,text='erwartet',fill='#bb4630',font=('Segoe UI',9,'bold'))
        for hit in others[:8]:
            end=hit['other_crc_end_s'];a=x(end-.025);b=x(end);c.create_rectangle(a,54,b,82,fill='#dcecff',outline='#286dad');c.create_text((a+b)/2,68,text=f"ID {hit['id']} R{hit['repeat']}",fill='#184e80',font=('Segoe UI',8,'bold'))
            crosslo=max(lo,a);crosshi=min(hi,b)
            if crosshi>crosslo:c.create_rectangle(crosslo,36,crosshi,52,fill='#f5b358',outline='')
        c.create_line(left,95,right,95,fill=MUTED);c.create_text(left,105,anchor='nw',text='0 ms',fill=MUTED);c.create_text(right,105,anchor='ne',text=f"{(stop-start)*1000:.1f} ms",fill=MUTED);c.create_text(left,127,anchor='w',text='Rot: erwartet, nicht CRC-bestätigt · Blau: CRC-bestätigt · Orange: modellierte Überlappung',fill=MUTED,font=('Segoe UI',9))
    def save(self):
        if self.busy or self.result is None:return
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json',initialfile='Zeitfenster-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json',filetypes=[('Modellnachweis','*.json')]);
        if path:
            try:write_report(path,self.result)
            except (OSError,ValueError) as e:messagebox.showerror('Zeitfenster',str(e),parent=self.root)
