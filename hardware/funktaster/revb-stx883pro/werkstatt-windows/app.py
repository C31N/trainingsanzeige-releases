"""Wasserfreunde Dalum – Windows Buzzer-Werkstatt."""
import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
import threading,queue,subprocess,datetime,json,webbrowser,csv,os,sys
import rf,programmer
ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
BLUE='#0077c7'; DARK='#102b49'; BG='#eaf3fa'; WHITE='#ffffff'; GREEN='#198851'; MUTED='#50657d'
class App:
    def __init__(self,root):
        self.root=root;root.title('Buzzer-Werkstatt | Wasserfreunde Dalum')
        sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
        w,h=min(1250,sw-50),min(860,sh-85)
        root.geometry(f'{w}x{h}+{max(0,(sw-w)//2)}+{max(0,(sh-h)//2-20)}');root.minsize(min(890,w),min(650,h))
        root.tk.call('tk','scaling',min(float(root.tk.call('tk','scaling')),1.35))
        root.configure(bg=BG);root.protocol('WM_DELETE_WINDOW',self.close)
        try:
            root.iconbitmap(str(ROOT/'Buzzer-Werkstatt.ico'))
        except tk.TclError:pass
        style=ttk.Style(root);style.theme_use('clam')
        style.configure('TFrame',background=BG);style.configure('Card.TFrame',background=WHITE)
        style.configure('TLabel',background=BG,foreground=DARK,font=('Segoe UI',11))
        style.configure('Card.TLabel',background=WHITE,foreground=DARK,font=('Segoe UI',11))
        style.configure('Heading.TLabel',background=WHITE,foreground=DARK,font=('Segoe UI',15,'bold'))
        style.configure('TButton',font=('Segoe UI',10,'bold'),padding=6,foreground=DARK,background='#e8f1f8',borderwidth=1)
        style.configure('TCheckbutton',background=WHITE,foreground=DARK,font=('Segoe UI',10))
        style.configure('Blue.TButton',background=BLUE,foreground=WHITE);style.map('Blue.TButton',background=[('disabled','#a6b8c5'),('active','#075c9f')])
        style.configure('TNotebook',background=BG,borderwidth=0);style.configure('TNotebook.Tab',padding=(15,8),font=('Segoe UI',11,'bold'))
        style.map('TNotebook.Tab',background=[('selected',BLUE)],foreground=[('selected',WHITE)])
        style.configure('Treeview',font=('Segoe UI',11),rowheight=27,background=WHITE,fieldbackground=WHITE)
        style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'),background='#e4f0fa',foreground=DARK)
        self.messages=queue.Queue();self.rx_stop=threading.Event();self.rx_process=None;self.rx_active=False;self.program_active=False
        self.counter=rf.Counters();self.plan={};self.rx_session=None;self.tools=programmer.detect_tools();self.port=tk.StringVar()
        self.status=tk.StringVar(value='Bereit • Empfang aus • keine Programmierung aktiv')
        hdr=tk.Frame(root,bg='#006bb5',padx=24,pady=9);hdr.pack(fill='x')
        try:
            self.header_logo=tk.PhotoImage(file=str(ROOT/'Buzzer-Logo.png')).subsample(3,3)
            tk.Label(hdr,image=self.header_logo,bg='#006bb5',borderwidth=0).pack(side='left',padx=(0,14))
        except tk.TclError:pass
        brand=tk.Frame(hdr,bg='#006bb5');brand.pack(side='left',fill='x',expand=True)
        tk.Label(brand,text='WASSERFREUNDE DALUM',font=('Segoe UI',11,'bold'),bg='#006bb5',fg='#d6edff').pack(anchor='w')
        tk.Label(brand,text='Buzzer-Werkstatt',font=('Segoe UI',23,'bold'),bg='#006bb5',fg=WHITE).pack(anchor='w')
        tk.Label(brand,text='Platinen · Bauteile · Programmierung · Live-Funkprüfung',font=('Segoe UI',11),bg='#006bb5',fg=WHITE).pack(anchor='w')
        ttk.Label(root,textvariable=self.status,padding=(18,5)).pack(side='bottom',fill='x')
        self.notebook=ttk.Notebook(root);self.notebook.pack(fill='both',expand=True,padx=15,pady=(10,5))
        self.rx=ttk.Frame(self.notebook,padding=10);self.program=ttk.Frame(self.notebook,padding=10);self.project=ttk.Frame(self.notebook,padding=10);self.acceptance=ttk.Frame(self.notebook,padding=10)
        self.notebook.add(self.rx,text='Funkprüfung');self.notebook.add(self.program,text='Programmierung');self.notebook.add(self.project,text='Platinen & Teile');self.notebook.add(self.acceptance,text='Abnahme & Protokolle')
        self.build_rx();self.build_program();self.build_project();self.build_acceptance();self.poll_job=self.root.after(70,self.poll)
    def card(self,parent,title):
        box=ttk.Frame(parent,style='Card.TFrame',padding=13);box.pack(fill='x',pady=(0,8))
        ttk.Label(box,text=title,style='Heading.TLabel').pack(anchor='w',pady=(0,7));return box
    def build_rx(self):
        top=self.card(self.rx,'Live-Empfang · 433 MHz · nur RX')
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x')
        self.startbtn=ttk.Button(row,text='▶ Live starten',style='Blue.TButton',command=self.start_rx);self.startbtn.pack(side='left',padx=(0,6))
        self.stopbtn=ttk.Button(row,text='■ Stoppen',command=self.stop_rx,state='disabled');self.stopbtn.pack(side='left',padx=6)
        self.replaybtn=ttk.Button(row,text='IQ-Datei auswerten',command=self.replay);self.replaybtn.pack(side='left',padx=6)
        ttk.Button(row,text='Prüfbericht speichern',command=self.export).pack(side='left',padx=6)
        ttk.Label(top,text='Nur CRC-geprüfte DIAMEX-V2-Telegramme, IDs 1–9. Keine HF-Leistungsmessung.',style='Card.TLabel').pack(anchor='w',pady=4)
        plan=self.card(self.rx,'Prüfplan: erwartete Handbetätigungen')
        row=ttk.Frame(plan,style='Card.TFrame');row.pack(fill='x')
        self.ids={i:tk.BooleanVar(value=i in (2,3)) for i in range(1,10)}
        for i,v in self.ids.items():ttk.Checkbutton(row,text=str(i),variable=v).pack(side='left',padx=4)
        self.expected=tk.StringVar(value='3')
        ttk.Label(row,text='Drücke je ID:',style='Card.TLabel').pack(side='left',padx=(18,4))
        ttk.Spinbox(row,from_=1,to=1000,textvariable=self.expected,width=6).pack(side='left')
        ttk.Button(row,text='Neue Prüfung',command=self.new_plan).pack(side='left',padx=10)
        holder=ttk.Frame(self.rx);holder.pack(fill='both',expand=True)
        self.table=ttk.Treeview(holder,columns=('id','events','frames','complete','expected','state'),show='headings',height=9)
        for k,t,w in [('id','Buzzer-ID',90),('events','Drücke',100),('frames','Telegramme',130),('complete','4/4 Drücke',120),('expected','Soll-Drücke',110),('state','Prüfstatus',220)]:
            self.table.heading(k,text=t);self.table.column(k,width=w,anchor='center')
        self.table.tag_configure('ok',foreground=GREEN);self.table.tag_configure('warn',foreground='#b45309')
        for i in range(1,10):self.table.insert('', 'end',iid=str(i),values=(f'{i:02d}',0,0,0,'—','Bereit'))
        self.table.pack(fill='both',expand=True)
        self.wave=tk.Canvas(self.rx,bg=WHITE,height=72,highlightthickness=0);self.wave.pack(fill='x',pady=(8,0))
        self.wave.create_text(18,15,anchor='nw',text='Live-Pegel relativ zum Rauschboden',fill=MUTED,font=('Segoe UI',10))
    def new_plan(self):
        if self.rx_active:return messagebox.showwarning('Prüfung','Zuerst Live-Empfang stoppen.')
        try:n=int(self.expected.get());assert 1<=n<=1000
        except Exception:return messagebox.showerror('Prüfplan','Bitte 1 bis 1.000 Drücke angeben.')
        self.plan={i:n for i,v in self.ids.items() if v.get()}
        if not self.plan:return messagebox.showwarning('Prüfplan','Mindestens eine ID auswählen.')
        self.counter=rf.Counters();self.rx_session=None;self.refresh();self.status.set('Neue Prüfung bereit · erwartete IDs '+', '.join(map(str,self.plan)))
    def refresh(self):
        for i in range(1,10):
            e,k,c=self.counter.row(i);n=self.plan.get(i);expected='—' if n is None else n
            if n is None:state='Empfangen' if e else 'Bereit';tag=''
            elif e==n:state='Alle Drücke erkannt' if k<4*n else 'Vollständig';tag='ok'
            elif e>n:state='Mehr als erwartet';tag='warn'
            else:state='Prüfung offen' if self.rx_active else 'Drücke fehlen';tag='warn' if not self.rx_active else ''
            self.table.item(str(i),values=(f'{i:02d}',e,f'{k}/{4*e}' if e else '0',c,expected,state),tags=(tag,) if tag else ())
    def rx_state(self,active):
        self.rx_active=active;self.startbtn.config(state='disabled' if active or self.program_active else 'normal')
        self.stopbtn.config(state='normal' if active else 'disabled');self.replaybtn.config(state='disabled' if active or self.program_active else 'normal')
        self.flashbtn.config(state='disabled' if active or self.program_active else 'normal')
        self.verifybtn.config(state='disabled' if active or self.program_active else 'normal')
        busy=active or self.program_active
        for button in (*self.step_buttons.values(),self.scanbtn,self.safecheck,self.overwritecheck):
            button.config(state='disabled' if busy else 'normal')
        for box in self.program_selectors:
            box.config(state='disabled' if busy else 'readonly')
    def begin_session(self,mode,name=None):
        # A previous PASS must never count toward a new capture or file.
        self.counter=rf.Counters()
        self.rx_session={'mode':mode,'source':name,'started':datetime.datetime.now().isoformat(),
                         'state':'running','finished':None}
        self.refresh()
    def start_rx(self):
        if self.rx_active or self.program_active:return
        exe=Path(self.tools_vars['hackrf'].get())
        if not exe.is_file():return messagebox.showerror('HackRF','HackRF-Tool nicht gefunden. Unter Programmierung → Werkzeuge Pfad setzen.')
        self.begin_session('live');self.rx_stop.clear();self.rx_state(True);self.status.set('Empfang läuft · kein Senden')
        threading.Thread(target=self.worker,args=(exe,None),daemon=True).start()
    def replay(self):
        if self.rx_active or self.program_active:return
        fn=filedialog.askopenfilename(filetypes=[('HackRF IQ','*.iq *.bin'),('Alle Dateien','*.*')])
        if not fn:return
        if Path(fn).stat().st_size%2:return messagebox.showerror('IQ-Datei','Datei hat ungerade Bytezahl.')
        self.begin_session('replay',Path(fn).name);self.rx_stop.clear();self.rx_state(True);self.status.set('Dateiauswertung · kein USB-Zugriff')
        threading.Thread(target=self.worker,args=(None,Path(fn)),daemon=True).start()
    def worker(self,exe,path):
        stream=rf.Stream();proc=None;log=None;outcome=('failed','Empfang nicht abgeschlossen')
        try:
            if path:
                f=path.open('rb')
            else:
                logdir=ROOT/'protokolle';logdir.mkdir(exist_ok=True)
                logfile=logdir/('hackrf-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.log')
                log=logfile.open('wb')
                proc=subprocess.Popen(rf.rx_command(exe),stdout=subprocess.PIPE,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                self.rx_process=proc;f=proc.stdout
            try:
                while not self.rx_stop.is_set():
                    raw=f.read(400_000)
                    if not raw:break
                    hits,db=stream.push(raw)
                    if db is not None:self.messages.put(('rf',(hits,db)))
                hits,db=stream.flush()
                if db is not None:self.messages.put(('rf',(hits,db)))
            finally:f.close()
            if proc and proc.poll() not in (0,None) and not self.rx_stop.is_set():raise RuntimeError('HackRF beendet. USB/Log prüfen.')
            if self.rx_stop.is_set():outcome=('stopped','Empfang gestoppt')
            elif path:outcome=('complete','Datei vollständig ausgewertet')
            else:outcome=('failed','HackRF-Empfang unerwartet beendet')
        except Exception as e:
            if self.rx_stop.is_set():outcome=('stopped','Empfang gestoppt')
            else:outcome=('failed','Fehler: '+str(e))
        finally:
            try:
                if proc and proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill();proc.wait(timeout=5)
            except Exception as e:outcome=('failed','Fehler beim Stoppen: '+str(e))
            if log:log.close()
            self.rx_process=None
            self.messages.put(('rx_end',outcome))
    def stop_rx(self):
        self.rx_stop.set()
        if self.rx_process and self.rx_process.poll() is None:self.rx_process.terminate()
    def draw(self,db):
        if not db:return
        w=max(self.wave.winfo_width(),100);h=max(self.wave.winfo_height(),70)
        self.wave.delete('signal')
        points=[]
        for i,v in enumerate(db):points.extend((10+i*(w-20)/max(len(db)-1,1),h-12-v/40*(h-35)))
        if len(points)>3:self.wave.create_line(*points,fill=BLUE,width=2,tags='signal')
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.json',initialfile='Buzzer-Pruefbericht.json',filetypes=[('JSON','*.json')])
        if not path:return
        r={'created':datetime.datetime.now().isoformat(),'capture':self.rx_session,'plan':self.plan,'summary':self.counter.summary(),'frames':self.counter.frames,'rx_only':True,'absolute_power_calibrated':False,'acceptance':'Nahbereich/CRC, keine elektrische oder Hallen-Endabnahme'}
        Path(path).write_text(json.dumps(r,indent=2),encoding='utf-8');self.status.set('Prüfbericht gespeichert: '+path)
    def build_program(self):
        top=self.card(self.program,'Programmierung · zwei getrennte Schritte')
        self.chip=tk.StringVar(value='U1');self.id=tk.StringVar(value='1');self.revision=tk.StringVar(value='B0.10')
        self.safe=tk.BooleanVar(value=False);self.overwrite=tk.BooleanVar(value=False)
        self.hint=tk.StringVar();self.safe_text=tk.StringVar();self.port_status=tk.StringVar()
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x',pady=(0,5))
        row.columnconfigure(0,weight=1);row.columnconfigure(1,weight=1)
        self.step_buttons={}
        for col,chip,label in ((0,'U1','1  UPDI Friend · J4 · ATtiny402'),(1,'U4','2  DIAMEX ISP · J5 · ATtiny13A')):
            button=ttk.Button(row,text=label,command=lambda c=chip:self.select_programmer(c))
            button.grid(row=0,column=col,sticky='ew',padx=(0,4) if col==0 else (4,0));self.step_buttons[chip]=button
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x',pady=(1,3))
        ttk.Label(row,text='Buzzer-ID:',style='Card.TLabel').pack(side='left')
        idbox=ttk.Combobox(row,textvariable=self.id,values=list(range(1,10)),width=5,state='readonly');idbox.pack(side='left',padx=6)
        ttk.Label(row,text='Revision:',style='Card.TLabel').pack(side='left',padx=(8,0))
        revbox=ttk.Combobox(row,textvariable=self.revision,values=['B0.10','B0.11'],width=7,state='readonly');revbox.pack(side='left',padx=6)
        ttk.Label(row,text='COM-Port:',style='Card.TLabel').pack(side='left',padx=(8,0))
        self.ports=ttk.Combobox(row,textvariable=self.port,width=10,state='readonly');self.ports.pack(side='left',padx=6)
        self.scanbtn=ttk.Button(row,text='USB suchen',command=self.refresh_ports);self.scanbtn.pack(side='left')
        self.program_selectors=(idbox,revbox,self.ports)
        ttk.Label(top,textvariable=self.port_status,style='Card.TLabel').pack(anchor='w',pady=(1,1))
        ttk.Label(top,textvariable=self.hint,style='Card.TLabel',wraplength=730).pack(anchor='w',pady=(1,4))
        for box in (idbox,revbox,self.ports):
            box.bind('<<ComboboxSelected>>',lambda _:self.reset_program_confirmation())
        self.safecheck=ttk.Checkbutton(top,textvariable=self.safe_text,variable=self.safe)
        self.safecheck.pack(anchor='w')
        self.overwritecheck=ttk.Checkbutton(top,text='Abweichende vorhandene Firmware bewusst überschreiben (Sicherung wird erstellt).',variable=self.overwrite)
        self.overwritecheck.pack(anchor='w')
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x',pady=(5,0))
        self.verifybtn=ttk.Button(row,command=lambda:self.program_start('verify'));self.verifybtn.pack(side='left',padx=(0,5))
        self.flashbtn=ttk.Button(row,style='Blue.TButton',command=lambda:self.program_start('program'));self.flashbtn.pack(side='left',padx=5)
        ttk.Button(row,text='Protokolle öffnen',command=lambda:self.open_local(ROOT/'protokolle')).pack(side='left',padx=5)
        self.tools_toggle=ttk.Button(self.program,text='Werkzeuge & Pfade anzeigen',command=self.toggle_tools)
        self.tools_toggle.pack(anchor='w',pady=(0,4))
        self.toolframe=ttk.Frame(self.program,style='Card.TFrame',padding=7)
        self.tools_vars={k:tk.StringVar(value=v) for k,v in self.tools.items()}
        for k in ('hackrf','pymcuprog','avrdude','avrdude_conf'):
            r=ttk.Frame(self.toolframe,style='Card.TFrame');r.pack(fill='x')
            ttk.Label(r,text=k,width=15,style='Card.TLabel').pack(side='left')
            ttk.Entry(r,textvariable=self.tools_vars[k]).pack(side='left',fill='x',expand=True,padx=3)
            ttk.Button(r,text='…',command=lambda key=k:self.choose_tool(key)).pack(side='left')
        self.program_log=tk.Text(self.program,height=4,bg=WHITE,fg=DARK,wrap='word',font=('Consolas',9));self.program_log.pack(fill='both',expand=True)
        self.refresh_ports()
    def toggle_tools(self):
        if self.toolframe.winfo_manager():
            self.toolframe.pack_forget();self.tools_toggle.config(text='Werkzeuge & Pfade anzeigen')
        else:
            self.toolframe.pack(fill='x',pady=(0,4),before=self.program_log);self.tools_toggle.config(text='Werkzeuge & Pfade ausblenden')
    def build_acceptance(self):
        a=self.card(self.acceptance,'Abnahme pro physischem Buzzer')
        row=ttk.Frame(a,style='Card.TFrame');row.pack(fill='x')
        self.acc_id=tk.StringVar(value='2');self.acc_rev=tk.StringVar(value='B0.10')
        ttk.Label(row,text='ID:',style='Card.TLabel').pack(side='left')
        ttk.Combobox(row,textvariable=self.acc_id,values=list(range(1,10)),width=5,state='readonly').pack(side='left',padx=8)
        ttk.Label(row,text='Revision:',style='Card.TLabel').pack(side='left',padx=(10,0))
        ttk.Combobox(row,textvariable=self.acc_rev,values=['B0.10','B0.11'],width=9,state='readonly').pack(side='left',padx=8)
        ttk.Label(a,text='Manuelle Messwerte nur eintragen, wenn tatsächlich gemessen. Keine automatische Hardwarefreigabe.',style='Card.TLabel',wraplength=1050).pack(anchor='w',pady=6)
        self.measure={}
        grid=ttk.Frame(a,style='Card.TFrame');grid.pack(fill='x')
        for n,label in enumerate(('Akkuspannung (V)','U1-Versorgung (V)','TX3V3 (V)','Ruhestrom (µA)','max. Temperatur (°C)','Taster-/Sendezeit (ms)')):
            v=tk.StringVar();self.measure[label]=v
            ttk.Label(grid,text=label,width=24,style='Card.TLabel').grid(row=n//2,column=2*(n%2),sticky='w',pady=3)
            ttk.Entry(grid,textvariable=v,width=14).grid(row=n//2,column=2*(n%2)+1,sticky='w',padx=(3,28))
        check=self.card(self.acceptance,'Prüfschritte (Betrieb und Sicherheit)')
        self.checks={}
        grid=ttk.Frame(check,style='Card.TFrame');grid.pack(fill='x')
        for n,label in enumerate(('Sichtprüfung und Antenne','U1 und U4 Rücklesung','Einzeltaster und Langdruck','Mehrere Buzzer gemeinsam','Hallenempfänger / korrekte ID','Akku nach längerer Ruhe','Kalibrierte HF-Messung')):
            v=tk.StringVar(value='Offen');self.checks[label]=v
            ttk.Label(grid,text=label,width=31,style='Card.TLabel').grid(row=n//2,column=2*(n%2),sticky='w',pady=3)
            ttk.Combobox(grid,textvariable=v,values=['Offen','Bestanden','Nicht bestanden'],width=15,state='readonly').grid(row=n//2,column=2*(n%2)+1,sticky='w',padx=(3,18))
        self.acc_note=tk.Text(self.acceptance,height=3,bg=WHITE,fg=DARK,wrap='word',font=('Segoe UI',10));self.acc_note.pack(fill='x',pady=4)
        row=ttk.Frame(self.acceptance);row.pack(fill='x')
        ttk.Button(row,text='Abnahmeprotokoll speichern',style='Blue.TButton',command=self.save_acceptance).pack(side='left',padx=4)
        ttk.Button(row,text='Bisherige Protokolle öffnen',command=lambda:self.open_local(ROOT/'protokolle')).pack(side='left',padx=4)
    def save_acceptance(self):
        r={'created':datetime.datetime.now().isoformat(),'id':int(self.acc_id.get()),'revision':self.acc_rev.get(),
           'manual_measurements':{k:v.get().strip() for k,v in self.measure.items()},'manual_checks':{k:v.get() for k,v in self.checks.items()},
           'comment':self.acc_note.get('1.0','end').strip(),'live_rx':self.counter.summary(),'automatic_release':False}
        folder=ROOT/'protokolle';folder.mkdir(exist_ok=True)
        p=folder/f"Abnahme-ID{r['id']:02d}-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.json"
        p.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
        self.status.set('Abnahmeprotokoll lokal gespeichert: '+p.name)
    def choose_tool(self,k):
        p=filedialog.askopenfilename()
        if p:self.tools_vars[k].set(p)
    def reset_program_confirmation(self):
        self.safe.set(False);self.overwrite.set(False)
    def select_programmer(self,chip):
        if self.program_active or self.rx_active:return
        if chip not in ('U1','U4'):raise ValueError('Unbekannter Programmierweg')
        self.chip.set(chip);self.refresh_ports()
    def refresh_ports(self):
        if self.program_active or self.rx_active:return
        chip=self.chip.get();updi=chip=='U1'
        for key,button in self.step_buttons.items():
            button.configure(style='Blue.TButton' if key==chip else 'TButton')
        try:
            from serial.tools import list_ports
            ids=(0x1a86,0x7523) if updi else (0x16c0,0x2a9b)
            ports=sorted({p.device for p in list_ports.comports() if (p.vid,p.pid)==ids})
        except (ImportError,OSError):ports=[]
        self.ports.config(values=ports);self.port.set(ports[0] if len(ports)==1 else '')
        name='UPDI Friend' if updi else 'DIAMEX'
        self.port_status.set(f'{name}: '+('kein passender USB-Adapter gefunden' if not ports else f'{len(ports)} passender Adapter / '+', '.join(ports)))
        self.hint.set('J4 · UPDI Friend auf 3 V · HOLD-Firmware für alle IDs identisch.' if updi else 'J5 · DIAMEX AVR-ISP2 · externe geregelte 3,3 V · beide Target-Schalter AUS · eigene Firmware je Buzzer-ID.')
        self.safe_text.set('J4 / 3 V bestätigt, Akku und DIAMEX getrennt.' if updi else 'J5 / 3,3 V bestätigt, beide Target-Schalter AUS, Akku und UPDI getrennt.')
        self.verifybtn.config(text=name+' · Nur lesen / prüfen')
        self.flashbtn.config(text=name+' · Programmieren & verifizieren')
        self.reset_program_confirmation()
    def program_start(self,mode):
        if self.program_active or self.rx_active:return
        if not self.safe.get():return messagebox.showwarning('Sicherheitsprüfung','Bitte zuerst Anschlussbedingungen bestätigen.')
        i=int(self.id.get());chip=self.chip.get();port=self.port.get();revision=self.revision.get()
        if not port:return messagebox.showwarning('USB','Kein passender COM-Port ausgewählt.')
        overwrite=self.overwrite.get()
        if mode=='program':
            if not messagebox.askyesno('Programmieren',f'Buzzer {i} / {revision} / {chip} an {port} schreiben? Sicherung vorab, danach unabhängiger Rücklesetest.'+('\nAbweichende vorhandene Firmware darf überschrieben werden.' if overwrite else '')):return
        tools={k:v.get() for k,v in self.tools_vars.items()}
        self.program_active=True;self.rx_state(False);self.safe.set(False);self.overwrite.set(False);self.status.set(f'Buzzer {i} / {chip}: {mode}')
        def work():
            try:
                r=programmer.operate(i,chip,port,tools,mode,overwrite,lambda s:self.messages.put(('log',s)),revision=revision)
                self.messages.put(('program_end','Vollständig verifiziert' if r['verified'] else 'Abweichung festgestellt; keine Abnahme'))
            except Exception as e:self.messages.put(('program_end','Gestoppt: '+str(e)))
        threading.Thread(target=work,daemon=True).start()
    def build_project(self):
        card=self.card(self.project,'Platinenrevision & Stücklisten')
        ttk.Label(card,text='B0.10-S2 · Bestandsgeräte in Dalum · 2 getrennte Controller · STX883PRO 433 MHz',style='Card.TLabel').pack(anchor='w')
        ttk.Label(card,text='B0.11 · Layout-Nachfolger (Fertigungsänderungen), keine automatische Hardwarefreigabe.',style='Card.TLabel').pack(anchor='w',pady=4)
        for label,url in [('B0.10 Praxisanleitung / Funknachweis','https://github.com/C31N/trainingsanzeige-releases/blob/codex/buzzer-b010-programmierpraxis-20261226/hardware/funktaster/revb-stx883pro/PROGRAMMIERUNG_B010_PRAXIS.md'),('B0.10 Original CAD, Gerber, BOM, PDF','https://github.com/C31N/trainingsanzeige-releases/tree/main/hardware/funktaster/revb-stx883pro/dokumentation-b10-d2'),('B0.11 Fertigungsunterlagen','https://github.com/C31N/trainingsanzeige-releases/tree/main/hardware/funktaster/revb-stx883pro/B0.11')]:
            ttk.Button(card,text=label,command=lambda u=url:webbrowser.open(u)).pack(fill='x',pady=3)
        localrow=ttk.Frame(card,style='Card.TFrame');localrow.pack(fill='x',pady=4)
        for label,folder in [('B0.10 Dateien lokal','B0.10'),('B0.11 Dateien lokal','B0.11')]:
            ttk.Button(localrow,text=label,command=lambda f=folder:self.open_project_file(ROOT/'project-data'/f)).pack(side='left',padx=4)
        ttk.Button(localrow,text='Praxisanleitung lokal',command=lambda:self.open_project_file(ROOT/'project-data'/'PRAKTISCHE_ANLEITUNG.md')).pack(side='left',padx=4)
        ttk.Label(card,text='Bestands- und Fertigungsdaten sind getrennt und über SHA-256 verifiziert. Stückliste beider Revisionen: 35 SMD-Positionen / 19 Typen.',style='Card.TLabel',wraplength=1050).pack(anchor='w',pady=4)
        partsframe=ttk.Frame(self.project);partsframe.pack(fill='both',expand=True,pady=6)
        table=ttk.Treeview(partsframe,columns=('group','part','value','code'),show='headings',height=10)
        scrollbar=ttk.Scrollbar(partsframe,orient='vertical',command=table.yview);table.configure(yscrollcommand=scrollbar.set);scrollbar.pack(side='right',fill='y')
        for k,t,w in [('group','Referenz',130),('part','Gehäuse',180),('value','Bauteil / Wert',300),('code','LCSC',120)]:table.heading(k,text=t);table.column(k,width=w)
        parts=ROOT/'parts.csv'
        if parts.exists():
            with parts.open(encoding='utf-8-sig',newline='') as f:
                for r in csv.DictReader(f,delimiter=';'):table.insert('', 'end',values=tuple(r[k] for k in ('reference','part','value','lcsc')))
        table.pack(side='left',fill='both',expand=True)
        ttk.Button(self.project,text='Lokale Protokolle öffnen',command=lambda:self.open_local(ROOT/'protokolle')).pack(fill='x')
    def open_project_file(self,p):
        if not p.exists():return messagebox.showwarning('Projektdaten','Lokale Originaldatei fehlt. GitHub-Link verwenden.')
        os.startfile(p)
    def open_local(self,p):
        p.mkdir(exist_ok=True);os.startfile(p)
    def poll(self):
        try:
            while True:
                k,v=self.messages.get_nowait()
                if k=='rf':self.counter.add(v[0]);self.refresh();self.draw(v[1])
                elif k=='rx_end':
                    state,status=v
                    if self.rx_session:
                        self.rx_session.update(state=state,finished=datetime.datetime.now().isoformat())
                    self.rx_state(False);self.status.set(status);self.refresh()
                elif k=='log':
                    self.program_log.insert('end',str(v).rstrip()+'\n');self.program_log.see('end')
                elif k=='program_end':
                    self.program_active=False;self.rx_state(False);self.status.set(v);self.program_log.insert('end',v+'\n');self.program_log.see('end')
        except queue.Empty:pass
        self.poll_job=self.root.after(70,self.poll)
    def close(self):
        if self.program_active:return messagebox.showwarning('Programmierung','Während eines Programmierlaufs nicht schließen.')
        self.stop_rx()
        self.root.after_cancel(self.poll_job)
        self.root.destroy()
if __name__=='__main__':
    root=tk.Tk();App(root);root.mainloop()
