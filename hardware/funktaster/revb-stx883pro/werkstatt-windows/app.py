"""Wasserfreunde Dalum – Windows Buzzer-Werkstatt."""
import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
import threading,queue,subprocess,datetime,json,webbrowser,csv,os,sys,stat
import rf,programmer
from signal_history import SignalHistory,color_for,lane_page
from acceptance_report import make_report,write_json_report
from evidence import evidence,slot_plan,slot_summary,capture_qualifies
from verguss_panel import VergussPanel
from collision_panel import CollisionPanel
ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
BLUE='#0077c7'; DARK='#102b49'; BG='#eaf3fa'; WHITE='#ffffff'; GREEN='#198851'; MUTED='#50657d'
def _replay_file_token(info):
    if not stat.S_ISREG(info.st_mode):raise ValueError('Nur eine regulaere IQ-Datei ist zulaessig.')
    if not info.st_size:raise ValueError('IQ-Datei ist leer.')
    if info.st_size%2:raise ValueError('Datei hat ungerade Bytezahl.')
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns)

def _open_replay_file(path):
    # Reject non-files before opening; verify the descriptor after opening too.
    _replay_file_token(path.stat())
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NONBLOCK',0))
    try:
        token=_replay_file_token(os.fstat(fd))
        file=os.fdopen(fd,'rb')
    except BaseException:
        os.close(fd);raise
    return file,token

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
        self.counter=rf.Counters();self.plan={};self.rx_session=None;self.history=SignalHistory();self.tools=programmer.detect_tools();self.port=tk.StringVar()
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
        self.verguss_tab=ttk.Frame(self.notebook,padding=10);self.notebook.add(self.verguss_tab,text='Vergussvergleich');self.verguss=VergussPanel(self.verguss_tab,self.root)
        self.collision_tab=ttk.Frame(self.notebook,padding=10);self.notebook.add(self.collision_tab,text='Zeitfenster');self.collision=CollisionPanel(self.collision_tab,self.root,lambda:self.rx_active or self.program_active or self.verguss.busy,self.collision_busy)
        self.build_rx();self.build_program();self.build_project();self.build_acceptance();self.notebook.bind('<<NotebookTabChanged>>',lambda _:self.refresh_acceptance() if self.notebook.select()==str(self.acceptance) else None);self.poll_job=self.root.after(70,self.poll)
    def collision_busy(self,busy):
        for tab in self.notebook.tabs():
            if tab!=str(self.collision_tab):self.notebook.tab(tab,state="disabled" if busy else "normal")
    def card(self,parent,title):
        box=ttk.Frame(parent,style='Card.TFrame',padding=13);box.pack(fill='x',pady=(0,8))
        ttk.Label(box,text=title,style='Heading.TLabel').pack(anchor='w',pady=(0,7));return box
    def build_rx(self):
        top=self.card(self.rx,'Funkprüfung · 433 MHz · nur Empfang')
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x')
        self.startbtn=ttk.Button(row,text='▶ Live starten',style='Blue.TButton',command=self.start_rx);self.startbtn.pack(side='left',padx=(0,5))
        self.stopbtn=ttk.Button(row,text='■ Stoppen',command=self.stop_rx,state='disabled');self.stopbtn.pack(side='left',padx=5)
        self.replaybtn=ttk.Button(row,text='IQ-Datei auswerten',command=self.replay);self.replaybtn.pack(side='left',padx=5)
        ttk.Button(row,text='Prüfbericht speichern',command=self.export).pack(side='left',padx=5)
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x',pady=(6,0))
        ttk.Label(row,text='Prüfplan:',style='Card.TLabel').pack(side='left',padx=(0,4))
        self.ids={i:tk.BooleanVar(value=i in (2,3)) for i in range(1,10)}
        for i,v in self.ids.items():ttk.Checkbutton(row,text=str(i),variable=v).pack(side='left',padx=2)
        self.expected=tk.StringVar(value='3')
        ttk.Label(row,text='Drücke je ID:',style='Card.TLabel').pack(side='left',padx=(12,3))
        ttk.Spinbox(row,from_=1,to=1000,textvariable=self.expected,width=5).pack(side='left')
        ttk.Button(row,text='Neue Prüfung',command=self.new_plan).pack(side='left',padx=6)
        self.extra_ids=set()
        self.extra_label=tk.StringVar(value='Weitere IDs (0)')
        self.extra_button=ttk.Button(row,textvariable=self.extra_label,command=self.choose_extra_ids)
        self.extra_button.pack(side='left',padx=(4,0))
        self.plan_note=tk.StringVar(value=slot_summary(self.plan))
        ttk.Label(top,textvariable=self.plan_note,style='Card.TLabel',wraplength=730,font=('Segoe UI',9)).pack(anchor='w',pady=(3,0))
        holder=ttk.Frame(self.rx);holder.pack(side='bottom',fill='x',pady=(6,0));self.table_holder=holder
        self.table=ttk.Treeview(holder,columns=('id','events','frames','complete','expected','state'),show='headings',height=2)
        for k,t,w in [('id','Buzzer-ID',70),('events','Drücke',70),('frames','Telegramme',110),('complete','4/4 Drücke',100),('expected','Soll-Drücke',90),('state','Prüfstatus',180)]:
            self.table.heading(k,text=t);self.table.column(k,width=w,minwidth=60,anchor='center')
        scroll=ttk.Scrollbar(holder,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y')
        self.table.tag_configure('ok',foreground=GREEN);self.table.tag_configure('warn',foreground='#b45309')
        for i in range(1,10):self.table.insert('', 'end',iid=str(i),values=(f'{i:02d}',0,0,0,'—','Bereit'))
        self.table.pack(fill='both',expand=True)
        holder.pack_forget()
        graph=ttk.Frame(self.rx,style='Card.TFrame',padding=8);graph.pack(fill='both',expand=True)
        row=ttk.Frame(graph,style='Card.TFrame');row.pack(fill='x')
        ttk.Label(row,text='Signalverlauf & Sender-Spuren',style='Heading.TLabel').pack(side='left')
        self.zoom=tk.StringVar(value='Gesamt');self.pan=tk.DoubleVar(value=100);self.focus_time=None;self.lane_page=0
        z=ttk.Combobox(row,textvariable=self.zoom,values=['Gesamt','5 Sekunden','1 Sekunde','0,2 Sekunden','50 ms','10 ms'],width=13,state='readonly');z.pack(side='right',padx=4)
        z.bind('<<ComboboxSelected>>',lambda _:self.change_zoom())
        self.table_toggle=ttk.Button(row,text='ID-Tabelle anzeigen',command=self.toggle_rx_table);self.table_toggle.pack(side='right',padx=4)
        ttk.Label(row,text='Zeitfenster:',style='Card.TLabel').pack(side='right')
        self.wave=tk.Canvas(graph,bg='#f7fbff',height=180,highlightthickness=1,highlightbackground='#d7e5ef');self.wave.pack(fill='both',expand=True,pady=(5,2))
        self.wave.bind('<Configure>',lambda _:self.redraw_signal())
        self.wave.bind('<Button-1>',self.inspect_signal)
        self.wave.bind('<Double-Button-1>',self.zoom_signal)
        row=ttk.Frame(graph,style='Card.TFrame');row.pack(fill='x')
        ttk.Label(row,text='Anfang',style='Card.TLabel').pack(side='left')
        ttk.Scale(row,from_=0,to=100,variable=self.pan,command=lambda _:self.redraw_signal()).pack(side='left',fill='x',expand=True,padx=6)
        ttk.Label(row,text='Ende',style='Card.TLabel').pack(side='left')
        self.lane_page_label=tk.StringVar(value='Spuren 1/1')
        self.lane_prev=ttk.Button(row,text='<',width=3,command=lambda:self.change_lane_page(-1),state='disabled');self.lane_prev.pack(side='left',padx=(8,2))
        ttk.Label(row,textvariable=self.lane_page_label,style='Card.TLabel').pack(side='left')
        self.lane_next=ttk.Button(row,text='>',width=3,command=lambda:self.change_lane_page(1),state='disabled');self.lane_next.pack(side='left',padx=(2,0))
        self.signal_detail=tk.StringVar(value='Relative Leistung · farbige CRC-Telegramme je ID · keine Kontaktzeitmessung')
        ttk.Label(graph,textvariable=self.signal_detail,style='Card.TLabel',font=('Segoe UI',9)).pack(anchor='w')
    def choose_extra_ids(self):
        if self.rx_active:return messagebox.showwarning('Prüfung','Zuerst Live-Empfang stoppen.')
        dialog=tk.Toplevel(self.root);dialog.title('Weitere Buzzer-IDs auswählen');dialog.transient(self.root);dialog.geometry('370x460');dialog.minsize(330,350)
        main=ttk.Frame(dialog,padding=12);main.pack(fill='both',expand=True)
        ttk.Label(main,text='Weitere Sender 10–255',style='Heading.TLabel').pack(anchor='w')
        ttk.Label(main,text='Eine oder mehrere IDs anklicken. Gleich belegte N9-Slots einzeln prüfen.',wraplength=330).pack(anchor='w',pady=(4,8))
        listframe=ttk.Frame(main);listframe.pack(fill='both',expand=True)
        values=list(range(10,256));box=tk.Listbox(listframe,selectmode=tk.MULTIPLE,exportselection=False,font=('Segoe UI',11),height=12)
        scroll=ttk.Scrollbar(listframe,orient='vertical',command=box.yview);box.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');box.pack(side='left',fill='both',expand=True)
        for j,i in enumerate(values):
            box.insert('end',f'ID {i:03d}   |   Slot {(i-1)%9+1}')
            if i in self.extra_ids:box.selection_set(j)
        bar=ttk.Frame(main);bar.pack(fill='x',pady=(8,0))
        ttk.Button(bar,text='Alle',command=lambda:box.selection_set(0,'end')).pack(side='left')
        ttk.Button(bar,text='Keine',command=lambda:box.selection_clear(0,'end')).pack(side='left',padx=5)
        def accept():
            self.extra_ids={values[j] for j in box.curselection()}
            self.extra_label.set(f'Weitere IDs ({len(self.extra_ids)})');dialog.destroy()
        ttk.Button(bar,text='Übernehmen',style='Blue.TButton',command=accept).pack(side='right')
        ttk.Button(bar,text='Abbrechen',command=dialog.destroy).pack(side='right',padx=4)
        dialog.grab_set();box.focus_set()
    def new_plan(self):
        if self.rx_active:return messagebox.showwarning('Prüfung','Zuerst Live-Empfang stoppen.')
        try:n=int(self.expected.get());assert 1<=n<=1000
        except Exception:return messagebox.showerror('Prüfplan','Bitte 1 bis 1.000 Drücke angeben.')
        chosen={i for i,v in self.ids.items() if v.get()}|set(self.extra_ids)
        if not chosen:return messagebox.showwarning('Prüfplan','Mindestens eine ID auswählen.')
        if any(type(i) is not int or not 1<=i<=255 for i in chosen):return messagebox.showerror('Prüfplan','Ungültige Sender-ID.')
        # Commit valid plan only after all checks; invalid/cancelled plans preserve existing evidence.
        self.plan={i:n for i in sorted(chosen)}
        self.counter=rf.Counters();self.rx_session=None;self.history.clear();self.lane_page=0;self.redraw_signal();self.refresh()
        self.plan_note.set(slot_summary(self.plan));self.status.set(f'Neue Prüfung bereit – {len(self.plan)} erwartete IDs')
    def refresh(self):
        visible=set(range(1,10))|set(self.plan)|{i for i in self.counter.records if self.counter.row(i)[0]}
        for item in self.table.get_children():
            if int(item) not in visible:self.table.delete(item)
        for i in sorted(visible):
            if not self.table.exists(str(i)):self.table.insert('', 'end',iid=str(i))
            e,k,c=self.counter.row(i);n=self.plan.get(i);expected='—' if n is None else n
            if n is None:state='Empfangen' if e else 'Bereit';tag=''
            elif e==n and k==4*n and c==n:
                cap=getattr(self,'rx_session',None)
                if cap is not None and not capture_qualifies(cap):
                    state='Vollständig (vorläufig)' if cap.get('state')=='running' else 'Aufnahme nicht vollständig ausgewertet'
                    tag='' if cap.get('state')=='running' else 'warn'
                else:state='Vollständig';tag='ok'
            elif e==n:state='Drücke erkannt; Telegramme fehlen';tag='warn'
            elif e>n:state='Mehr als erwartet';tag='warn'
            else:state='Prüfung offen' if self.rx_active else 'Drücke fehlen';tag='warn' if not self.rx_active else ''
            self.table.item(str(i),values=(f'{i:02d}',e,f'{k}/{4*e}' if e else '0',c,expected,state),tags=(tag,) if tag else ())
        if self.plan and len(self.plan)<=2:self.table.see(str(max(self.plan)))
    def rx_state(self,active):
        self.rx_active=active;self.startbtn.config(state='disabled' if active or self.program_active else 'normal')
        self.stopbtn.config(state='normal' if active else 'disabled');self.replaybtn.config(state='disabled' if active or self.program_active else 'normal')
        self.flashbtn.config(state='disabled' if active or self.program_active else 'normal')
        self.verifybtn.config(state='disabled' if active or self.program_active else 'normal')
        busy=active or self.program_active
        for button in (*self.step_buttons.values(),self.scanbtn,self.safecheck,self.overwritecheck):
            button.config(state='disabled' if busy else 'normal')
        for box in (*self.program_selectors,*getattr(self,'acceptance_selectors',())):
            box.config(state='disabled' if busy else 'readonly')
    def begin_session(self,mode,name=None):
        # A previous PASS must never count toward a new capture or file.
        self.counter=rf.Counters()
        if hasattr(self,'history'):
            self.history.clear();self.focus_time=None;self.lane_page=0;self.pan.set(100);self.redraw_signal()
        self.rx_session={'mode':mode,'source':name,'started':datetime.datetime.now().isoformat(),
                         'state':'starting' if mode=='live' else 'running','finished':None}
        self.refresh()
    def start_rx(self):
        if self.rx_active or self.program_active:return
        if getattr(getattr(self,"collision",None),"busy",False):return
        exe=Path(self.tools_vars['hackrf'].get())
        if not exe.is_file():return messagebox.showerror('HackRF','HackRF-Tool nicht gefunden. Unter Programmierung → Werkzeuge Pfad setzen.')
        self.begin_session('live');self.rx_stop.clear();self.rx_state(True);self.status.set('Empfang startet · noch keine IQ-Daten')
        threading.Thread(target=self.worker,args=(exe,None),daemon=True).start()
    def replay(self):
        if self.rx_active or self.program_active:return
        if getattr(getattr(self,"collision",None),"busy",False):return
        fn=filedialog.askopenfilename(filetypes=[('HackRF IQ','*.iq *.bin'),('Alle Dateien','*.*')])
        if not fn:return
        path=Path(fn)
        try:
            opened,token=_open_replay_file(path)
            opened.close()
        except (OSError,ValueError) as e:return messagebox.showerror('IQ-Datei',str(e))
        self.begin_session('replay',path.name);self.rx_stop.clear();self.rx_state(True);self.status.set('Dateiauswertung · kein USB-Zugriff')
        threading.Thread(target=self.worker,args=(None,path,token),daemon=True).start()
    def worker(self,exe,path,expected_token=None):
        stream=rf.Stream();proc=None;log=None;outcome=('failed','Empfang nicht abgeschlossen');live_started=False
        try:
            if path:
                f,token=_open_replay_file(path)
            else:
                logdir=ROOT/'protokolle';logdir.mkdir(exist_ok=True)
                logfile=logdir/('hackrf-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.log')
                log=logfile.open('wb')
                proc=subprocess.Popen(rf.rx_command(exe),stdout=subprocess.PIPE,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                self.rx_process=proc;f=proc.stdout
            try:
                if path and expected_token is not None and token!=expected_token:
                    raise ValueError('IQ-Datei wurde seit der Auswahl veraendert.')
                read_bytes=0
                while not self.rx_stop.is_set():
                    raw=f.read(400_000)
                    if not raw:break
                    read_bytes+=len(raw)
                    hits,db=stream.push(raw)
                    if not path and not live_started and read_bytes>=2*rf.BLOCK:
                        # One complete input envelope bin is the first evidence of IQ data.
                        live_started=True;self.messages.put(('rx_started',read_bytes))
                    if db is not None:self.messages.put(('rf',(hits,db,stream.display_bounds)))
                if path and not self.rx_stop.is_set():
                    if read_bytes!=token[2] or _replay_file_token(os.fstat(f.fileno()))!=token:
                        raise ValueError('IQ-Datei wurde waehrend der Auswertung veraendert.')
                hits,db=stream.flush()
                if db is not None:self.messages.put(('rf',(hits,db,stream.display_bounds)))
            finally:f.close()
            if not path and not live_started:
                # A requested stop can race a failed USB open or empty input.
                # No complete IQ bin means this is not an acquisition.
                outcome=('failed','Keine auswertbaren IQ-Daten empfangen. HackRF, USB und Log prüfen.')
            elif proc and proc.poll() not in (0,None) and not self.rx_stop.is_set():raise RuntimeError('HackRF beendet. USB/Log prüfen.')
            elif self.rx_stop.is_set():outcome=('stopped','Empfang gestoppt')
            elif path:outcome=('complete','Datei vollständig ausgewertet')
            else:outcome=('failed','HackRF-Empfang unerwartet beendet')
        except Exception as e:
            if self.rx_stop.is_set() and (path or live_started):outcome=('stopped','Empfang gestoppt')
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
    def toggle_rx_table(self):
        if self.table_holder.winfo_manager():
            self.table_holder.pack_forget();self.table_toggle.config(text='ID-Tabelle anzeigen')
        else:
            self.table_holder.pack(side='bottom',fill='x',pady=(6,0),before=self.wave.master);self.table_toggle.config(text='Diagramm groß')
        self.root.after_idle(self.redraw_signal)
    COLORS={1:'#6f42c1',2:'#0875c1',3:'#e56e12',4:'#1b8c5b',5:'#c52e50',6:'#77543a',7:'#748100',8:'#207a80',9:'#505aa6'}
    def zoom_seconds(self):
        return {'5 Sekunden':5,'1 Sekunde':1,'0,2 Sekunden':.2,'50 ms':.05,'10 ms':.01}.get(self.zoom.get())
    def signal_window(self):
        return self.history.window(self.zoom_seconds(),self.pan.get())
    def change_zoom(self):
        duration=self.zoom_seconds();a,b=self.history.bounds()
        if self.focus_time is not None and duration and b-a>duration:
            self.pan.set(max(0,min(100,100*(self.focus_time-duration/2-a)/(b-a-duration))))
        self.redraw_signal()
    def zoom_signal(self,event):
        self.inspect_signal(event);self.zoom.set('50 ms');self.change_zoom()
    def change_lane_page(self,step):
        self.lane_page=max(0,self.lane_page+step);self.redraw_signal()
    def set_lane_page_status(self,index,total):
        self.lane_page=index;self.lane_page_label.set(f'Spuren {index+1}/{total}')
        self.lane_prev.configure(state='normal' if index>0 else 'disabled')
        self.lane_next.configure(state='normal' if index+1<total else 'disabled')
    def redraw_signal(self):
        if not hasattr(self,'wave') or not hasattr(self,'signal_detail'):return
        c=self.wave;w=max(c.winfo_width(),120);h=max(c.winfo_height(),100);c.delete('all')
        a,b=self.signal_window()
        if b<=a:
            self.chart_geometry=(0,0,0,0)
            self.set_lane_page_status(0,1)
            c.create_text(w/2,h/2,text='Noch kein Signal · Live starten oder IQ-Datei laden',fill=MUTED,font=('Segoe UI',11,'bold'));return
        ids=sorted(set(self.plan)|{i for i in self.counter.records if self.counter.row(i)[0]})
        if not ids:ids=[i for i,v in self.ids.items() if v.get()] or [1,2,3]
        if len(ids)>9:ids=sorted(set(self.plan)|{f[1] for f in self.counter.frames if a<=f[0]<=b}) or ids
        ids,page,total=lane_page(ids,self.lane_page)
        self.set_lane_page_status(page,total)
        left=103;right=w-13;top=14;bottom=h-25
        lanes=max(7,min(19,int((bottom-top)*.50/max(1,len(ids)))))
        powerbottom=max(top+26,bottom-len(ids)*lanes-11)
        plotwidth=max(1,int(right-left))
        def x(t):return left+(t-a)/(b-a)*(right-left)
        for v in (0,10,20,30,40):
            y=powerbottom-v/40*(powerbottom-top)
            c.create_line(left,y,right,y,fill='#dce8f1')
            c.create_text(left-7,y,text=str(v),anchor='e',fill=MUTED,font=('Segoe UI',8))
        c.create_text(4,top-5,text='dB rel.',anchor='nw',fill=MUTED,font=('Segoe UI',8))
        for j in range(6):
            t=a+(b-a)*j/5;xx=x(t);c.create_line(xx,top,xx,bottom,fill='#dfebf4')
            c.create_text(xx,bottom+4,text=f'{t:.{4 if b-a<.08 else 3 if b-a<.8 else 2}f}s',anchor='n',fill=MUTED,font=('Segoe UI',8))
        prev=None
        for ix,v in enumerate(self.history.peaks(a,b,plotwidth)):
            if v is None:
                prev=None
                continue
            pp=(left+ix,powerbottom-max(0,min(40,v))/40*(powerbottom-top))
            if prev is not None:
                c.create_polygon(prev[0],powerbottom,*prev,*pp,pp[0],powerbottom,fill='#dceefc',outline='')
                c.create_line(*prev,*pp,fill='#0866a9',width=2)
            else:c.create_line(pp[0],powerbottom,*pp,fill='#0866a9',width=2)
            prev=pp
        for n,i in enumerate(ids):
            yy=powerbottom+12+n*lanes
            c.create_rectangle(left,yy-5,right,yy+max(4,lanes-6),fill='#eef5fb' if n%2==0 else '#f7fbff',outline='')
            c.create_text(left-7,yy+2,text=f'ID {i} | {self.counter.row(i)[0]} D / {self.counter.row(i)[1]} T',anchor='e',font=('Segoe UI',8,'bold'),fill=color_for(i))
        for t,i,event,rep in self.counter.frames:
            if i not in ids or not a<=t<=b:continue
            yy=powerbottom+12+ids.index(i)*lanes
            xx=x(t);c.create_line(xx,yy-5,xx,yy+max(4,lanes-6),fill=color_for(i),width=4)
            if rep==0:c.create_oval(xx-3,yy-2,xx+3,yy+4,fill=color_for(i),outline='white')
        self.chart_geometry=(a,b,left,right)
        self.signal_detail.set(f'{a:.3f}–{b:.3f} s · 50 µs Hüllkurve · D=Drücke / T=Telegramme · max. 120 s')
    def inspect_signal(self,event):
        if not hasattr(self,'chart_geometry'):return
        a,b,left,right=self.chart_geometry
        if not left<=event.x<=right or b<=a:return
        t=a+(event.x-left)/(right-left)*(b-a);self.focus_time=t
        frames=[f for f in self.counter.frames if abs(f[0]-t)<=max(.015,(b-a)*.02) and a<=f[0]<=b]
        if frames:
            f=min(frames,key=lambda q:abs(q[0]-t));self.focus_time=f[0]-.008
            self.signal_detail.set(f'{f[0]:.4f} s · ID {f[1]} · Ereignis {f[2]} · Wiederholung {f[3]+1}/4 (Telegrammzeit)')
        else:self.signal_detail.set(f'{t:.3f} s · kein CRC-geprüftes Telegramm an dieser Stelle')
    def export(self):
        now=datetime.datetime.now()
        suggested='Buzzer-Pruefbericht-'+now.strftime('%Y%m%d-%H%M%S-%f')+'.json'
        path=filedialog.asksaveasfilename(defaultextension='.json',initialfile=suggested,filetypes=[('JSON','*.json')])
        if not path:return
        r={'created':now.isoformat(),'capture':self.rx_session,'plan':self.plan,'summary':self.counter.summary(),'frames':self.counter.frames,'rx_only':True,'absolute_power_calibrated':False,'slot_plan':slot_plan(self.plan),'acceptance':'Nahbereich/CRC, keine elektrische oder Hallen-Endabnahme'}
        try:write_json_report(Path(path),r)
        except Exception as e:
            self.status.set('Prüfbericht nicht gespeichert; vorhandene Dateien unveraendert.')
            messagebox.showerror('Prüfbericht',str(e));return
        self.status.set('Prüfbericht gespeichert: '+path)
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
        idbox=ttk.Combobox(row,textvariable=self.id,values=list(range(1,256)),width=5,state='readonly');idbox.pack(side='left',padx=6)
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
        ttk.Label(self.toolframe,text='Standard: programmlokaler Ordner „tools“.',style='Card.TLabel').pack(anchor='w')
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
        top=self.card(self.acceptance,'Abnahme · automatisch aus gespeicherten Prüfdaten')
        row=ttk.Frame(top,style='Card.TFrame');row.pack(fill='x')
        self.acc_id=self.id;self.acc_rev=self.revision
        ttk.Label(row,text='Buzzer-ID:',style='Card.TLabel').pack(side='left')
        i=ttk.Combobox(row,textvariable=self.acc_id,values=list(range(1,256)),width=5,state='readonly');i.pack(side='left',padx=6)
        ttk.Label(row,text='Revision:',style='Card.TLabel').pack(side='left',padx=(8,0))
        v=ttk.Combobox(row,textvariable=self.acc_rev,values=['B0.10','B0.11'],width=7,state='readonly');v.pack(side='left',padx=6)
        self.acceptance_selectors=(i,v)
        for box in (i,v):box.bind('<<ComboboxSelected>>',lambda _:(self.reset_program_confirmation(),self.refresh_acceptance()))
        ttk.Button(row,text='Nachweise aktualisieren',command=self.refresh_acceptance).pack(side='right')
        self.acc_status=tk.StringVar()
        ttk.Label(top,textvariable=self.acc_status,style='Card.TLabel',foreground=BLUE,font=('Segoe UI',11,'bold')).pack(anchor='w',pady=(5,0))
        cards=ttk.Frame(self.acceptance);cards.pack(fill='x',pady=(0,8))
        self.evidence_widgets={}
        for col,key,title in ((0,'U1','UPDI · U1'),(1,'U4','DIAMEX · U4'),(2,'RF','Funkprüfung')):
            cards.columnconfigure(col,weight=1,uniform='ev')
            card=tk.Frame(cards,bg=WHITE,highlightbackground='#d7e5ef',highlightthickness=1,padx=10,pady=8)
            card.grid(row=0,column=col,sticky='nsew',padx=(0,5) if col!=2 else (0,0))
            tk.Label(card,text=title,bg=WHITE,fg=DARK,font=('Segoe UI',13,'bold'),anchor='w').pack(fill='x')
            badge=tk.Label(card,text='OFFEN',font=('Segoe UI',13,'bold'),anchor='w',pady=6,padx=7)
            badge.pack(fill='x',pady=4)
            detail=tk.Label(card,text='',bg=WHITE,fg=MUTED,font=('Segoe UI',10),wraplength=230,justify='left',anchor='nw')
            detail.pack(fill='both',expand=True)
            self.evidence_widgets[key]=(badge,detail)
        body=ttk.Frame(self.acceptance,style='Card.TFrame',padding=7);body.pack(fill='both',expand=True)
        self.acc_capture=tk.StringVar(value='Noch keine Aufnahme')
        ttk.Label(body,textvariable=self.acc_capture,style='Card.TLabel',wraplength=730,font=('Segoe UI',10)).pack(anchor='w',pady=(0,2))
        self.acc_metrics=tk.StringVar(value='0 Drücke   |   0 Telegramme   |   0 vollständig')
        ttk.Label(body,textvariable=self.acc_metrics,style='Card.TLabel',foreground=BLUE,font=('Segoe UI',13,'bold')).pack(anchor='w')
        ttk.Label(body,text='Nicht automatisch prüfbar: Spannung, Strom, Temperatur, Hallenempfänger, Reichweite und physische Zeitgenauigkeit.',wraplength=730,style='Card.TLabel',font=('Segoe UI',8)).pack(anchor='w',pady=(2,0))
        row=ttk.Frame(self.acceptance);row.pack(side='bottom',fill='x',pady=(5,0),before=cards)
        self.acc_save=ttk.Button(row,text='PDF & JSON automatisch speichern',style='Blue.TButton',command=self.save_acceptance);self.acc_save.pack(side='left',padx=4)
        ttk.Button(row,text='Bisherige Protokolle öffnen',command=lambda:self.open_local(ROOT/'protokolle')).pack(side='left',padx=4)
        self.last_pdf=None
        self.pdf_open=ttk.Button(row,text='Letztes PDF öffnen',state='disabled',command=lambda:self.open_project_file(self.last_pdf));self.pdf_open.pack(side='left',padx=4)
        self.refresh_acceptance()
    def refresh_acceptance(self):
        if not hasattr(self,'evidence_widgets'):return
        i=int(self.acc_id.get());rev=self.acc_rev.get()
        self.current_evidence=evidence(ROOT,i,rev,self.rx_session,self.plan,self.counter)
        colors={'BELEGT':('#e2f5e9','#176b44'),'OFFEN':('#eef3f8','#50657d'),'ABWEICHUNG':('#fff0e2','#b45309'),'BEOBACHTET':('#e2effd','#0962a0')}
        for key,(badge,detail) in self.evidence_widgets.items():
            r=self.current_evidence[key];bg,fg=colors[r['status']]
            badge.config(text=r['status'],bg=bg,fg=fg);detail.config(text=r['detail'])
        n=sum(self.current_evidence[k]['status']=='BELEGT' for k in ('U1','U4','RF'))
        self.acc_status.set(f'{n}/3 dokumentierte Nachweisbereiche · keine automatische Betriebsfreigabe')
        cap=self.rx_session or {}
        state={'complete':'vollständig ausgewertet','stopped':'gestoppt','starting':'startet (noch keine IQ-Daten)','running':'läuft','failed':'fehlgeschlagen'}.get(cap.get('state'),'keine Sitzung')
        self.acc_capture.set(f"Quelle: {cap.get('source') or cap.get('mode') or 'keine'}   |   Status: {state}\n{slot_summary(self.plan)}")
        f=self.current_evidence['RF']
        self.acc_metrics.set(f"{f['events']} Drücke   |   {f['frames']} CRC-Telegramme   |   {f['complete_events']} mit 4/4")
    def save_acceptance(self):
        self.refresh_acceptance()
        r={'created':datetime.datetime.now().isoformat(),'id':int(self.acc_id.get()),'revision':self.acc_rev.get(),
           'automatic_evidence':self.current_evidence,'live_capture':self.rx_session,'live_rx':self.counter.summary(),'automatic_release':False}
        try:
            folder=ROOT/'protokolle';folder.mkdir(exist_ok=True)
            p=folder/f"Abnahme-ID{r['id']:02d}-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.json"
            pdf=p.with_suffix('.pdf')
            if pdf.exists() or pdf.is_symlink():raise FileExistsError(f'Protokoll existiert bereits: {pdf.name}')
            write_json_report(p,r)
        except Exception as e:
            self.status.set('Protokoll nicht gespeichert; vorhandene Dateien unveraendert.')
            messagebox.showerror('Protokoll',str(e));return
        try:make_report(pdf,r,self.history,self.counter.frames,ROOT/'Buzzer-Logo.png')
        except Exception as e:
            self.status.set('JSON gespeichert; PDF konnte nicht erzeugt werden.')
            messagebox.showerror('PDF',str(e));return
        self.last_pdf=pdf;self.pdf_open.config(state='normal')
        self.status.set('PDF und JSON gespeichert: '+pdf.name)
    def choose_tool(self,k):
        p=filedialog.askopenfilename()
        if p:self.tools_vars[k].set(p)
    def reset_program_confirmation(self):
        self.safe.set(False);self.overwrite.set(False)
    def select_programmer(self,chip):
        if self.program_active or self.rx_active:return
        if chip not in ('U1','U4'):raise ValueError('Unbekannter Programmierweg')
        if self.chip.get()!=chip:self.port.set('')
        self.chip.set(chip);self.refresh_ports()
    def refresh_ports(self,auto_select=True):
        if self.program_active or self.rx_active:return
        chip=self.chip.get();updi=chip=='U1'
        for key,button in self.step_buttons.items():
            button.configure(style='Blue.TButton' if key==chip else 'TButton')
        try:
            from serial.tools import list_ports
            ids=(0x1a86,0x7523) if updi else (0x16c0,0x2a9b)
            ports=sorted({p.device for p in list_ports.comports() if (p.vid,p.pid)==ids})
        except (ImportError,OSError):ports=[]
        previous=self.port.get()
        self.ports.config(values=ports)
        # Preserve a still-present selection; never substitute a different port
        # for a disappeared one during a detection refresh.
        self.port.set(previous if previous in ports else (ports[0] if auto_select and not previous and len(ports)==1 else ''))
        name='UPDI Friend' if updi else 'DIAMEX'
        self.port_status.set(f'{name}: '+('kein passender USB-Adapter gefunden' if not ports else f'{len(ports)} passender Adapter / '+', '.join(ports)))
        self.hint.set('J4 · UPDI Friend auf 3 V · HOLD-Firmware für alle IDs identisch.' if updi else 'J5 · DIAMEX AVR-ISP2 · externe geregelte 3,3 V · beide Target-Schalter AUS · eigene Firmware je Buzzer-ID.')
        self.safe_text.set('J4 / 3 V bestätigt, Akku und DIAMEX getrennt.' if updi else 'J5 / 3,3 V bestätigt, beide Target-Schalter AUS, Akku und UPDI getrennt.')
        self.verifybtn.config(text=name+' · Nur lesen / prüfen')
        self.flashbtn.config(text=name+' · Programmieren & verifizieren')
        self.reset_program_confirmation()
    def program_start(self,mode):
        if self.program_active or self.rx_active:return
        if getattr(getattr(self,"collision",None),"busy",False):return
        if not self.safe.get():return messagebox.showwarning('Sicherheitsprüfung','Bitte zuerst Anschlussbedingungen bestätigen.')
        i=int(self.id.get());chip=self.chip.get();port=self.port.get();revision=self.revision.get()
        try:present=bool(port) and programmer.port_ok(port,chip)
        except (ImportError,OSError):present=False
        if not present:
            # Refresh detection but require the operator to choose again. A new
            # port is never substituted for the one confirmed before a read/write.
            self.port.set('');self.refresh_ports(auto_select=False)
            selected=port or 'kein COM-Port'
            return messagebox.showwarning('USB',f'{selected}: nicht eindeutig als passender USB-Adapter vorhanden.\n{self.port_status.get()}\nBitte COM-Port neu auswählen und Anschlussbedingungen erneut bestätigen. Kein Lese- oder Schreibvorgang gestartet.')
        overwrite=self.overwrite.get()
        if mode=='program':
            if chip=='U4' and i>9 and not messagebox.askyesno('Erweiterte Sender-ID',f'ID {i} nutzt N9-Funkslot {(i-1)%9+1}. Höchstens neun unterschiedliche Slots je Gruppe; IDs mit gleichem Slot können kollidieren. Erweiterte ID noch nicht am realen Hallenempfänger geprüft. Fortsetzen?'):return
            if not messagebox.askyesno('Programmieren',f'Buzzer {i} / {revision} / {chip} an {port} schreiben? Sicherung vorab, danach unabhängiger Rücklesetest.'+('\nAbweichende vorhandene Firmware darf überschrieben werden.' if overwrite else '')):return
        tools={k:v.get() for k,v in self.tools_vars.items()}
        self.program_active=True;self.rx_state(False);self.safe.set(False);self.overwrite.set(False);self.status.set(f'Buzzer {i} / {chip}: {mode}')
        def work():
            try:
                r=programmer.operate(i,chip,port,tools,mode,overwrite,lambda s:self.messages.put(('log',s)),revision=revision)
                identity=r.get('detected_id')
                if chip=='U4' and mode=='verify' and identity is not None:
                    self.messages.put(('program_identity',identity))
                detail=(f'DIAMEX-ID {identity} erkannt · ' if identity is not None else 'DIAMEX-ID unbekannt · ' if chip=='U4' else '')
                self.messages.put(('program_end',detail+('Vollständig verifiziert' if r['verified'] else 'Abweichung festgestellt; keine Abnahme')))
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
        changed=False
        try:
            while True:
                k,v=self.messages.get_nowait()
                if k=='rf':
                    self.counter.add(v[0]);self.history.add(*v[2],v[1]);changed=True
                elif k=='rx_started':
                    if self.rx_session and self.rx_session.get('mode')=='live' and self.rx_session.get('state')=='starting' and not self.rx_stop.is_set():
                        self.rx_session['state']='running';self.status.set('Empfang läuft · kein Senden');self.refresh_acceptance()
                elif k=='rx_end':
                    state,status=v
                    if self.rx_session:
                        self.rx_session.update(state=state,finished=datetime.datetime.now().isoformat())
                    self.rx_state(False);self.status.set(status);self.refresh();self.refresh_acceptance()
                elif k=='log':
                    self.program_log.insert('end',str(v).rstrip()+'\n');self.program_log.see('end')
                elif k=='program_identity':self.id.set(str(v));self.reset_program_confirmation()
                elif k=='program_end':
                    self.program_active=False;self.rx_state(False);self.status.set(v);self.program_log.insert('end',v+'\n');self.program_log.see('end');self.refresh_acceptance()
        except queue.Empty:pass
        if changed:self.refresh();self.redraw_signal()
        self.poll_job=self.root.after(70,self.poll)
    def close(self):
        if self.collision.busy:return messagebox.showwarning("Zeitfenster","Bitte laufende IQ-Auswertung abwarten.")
        if self.verguss.busy:return messagebox.showwarning('Vergussvergleich','Bitte laufende IQ-Auswertung abwarten.')
        if self.program_active:return messagebox.showwarning('Programmierung','Während eines Programmierlaufs nicht schließen.')
        self.stop_rx()
        self.root.after_cancel(self.poll_job)
        self.root.destroy()
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--selftest-collision':
        from collision_timing import diagnose
        try:
            def single(i):return [(1+event*2+dt,i,event,rep) for event in range(3) for rep,dt in enumerate((0,.084,.381,.732))]
            def combined(i,t,reps):return [(t+dt,i,9,rep) for rep,dt in enumerate((0,.084,.381,.732)) if rep in reps]
            r=diagnose([single(2),single(3)],combined(2,5,range(4))+combined(3,5.010,{2,3}))
            assert r['model_only'] and r['overlap_candidates']==2 and not r['actual_missing_sender_crc_confirmed']
            with open(sys.argv[2],'x',encoding='utf-8') as out:json.dump(r,out,indent=2)
        except Exception:sys.exit(1)
    elif len(sys.argv)==6 and sys.argv[1]=='--selftest-collision-iq':
        from collision_timing import diagnose_files
        try:
            r=diagnose_files(sys.argv[2:4],sys.argv[4])
            with open(sys.argv[5],'x',encoding='utf-8') as out:json.dump(r,out,indent=2,allow_nan=False)
        except Exception:sys.exit(1)
    elif len(sys.argv)==3 and sys.argv[1]=='--selftest-plan':
        try:
            all_ids=slot_plan(range(1,256));shared=slot_plan([1,10,19]);unique=slot_plan(range(1,10))
            assert all_ids['ids']==list(range(1,256)) and all_ids['unique_slots']==9 and len(all_ids['shared_slots'])==9
            assert shared['shared_slots']=={'1':[1,10,19]} and not shared['simultaneous_qualified'] and not unique['shared_slots'] and not unique['simultaneous_qualified']
            with open(sys.argv[2],'x',encoding='utf-8') as out:json.dump({'testonly':True,'all_ids':len(all_ids['ids']),'slots':all_ids['unique_slots'],'shared_slot_fixture':shared['shared_slots'],'unique_slots_not_simultaneous_certification':True,'hardware_access':False},out,indent=2)
        except Exception:
            sys.exit(1)
    elif len(sys.argv)==3 and sys.argv[1]=='--selftest-evidence':
        from evidence import selftest_isolation
        try:
            proof=selftest_isolation(ROOT)
            with open(sys.argv[2],'x',encoding='utf-8') as out:json.dump(proof,out,indent=2)
        except Exception:
            sys.exit(1)
    elif len(sys.argv)==4 and sys.argv[1]=='--selftest-verguss':
        # Packaged acceptance only: existing capture, never connect to device.
        import time
        root=tk.Tk();root.withdraw();app=App(root);panel=app.verguss
        panel.before.set(sys.argv[2]);panel.ident.set('2')
        panel.run_button.invoke()
        end=time.monotonic()+60
        while panel.busy and time.monotonic()<end:
            root.update();time.sleep(.03)
        assert not panel.busy and panel.result is not None
        before=panel.result['before']
        assert before['decoded_presses']==3 and before['complete_presses']==3 and abs(before['clip_max']-.29525)<1e-8
        assert panel.result['change_db'] is None and not panel.result['valid_for_comparison']
        with open(sys.argv[3],'x',encoding='utf-8') as proof:
            json.dump({'testonly':True,'tabs':len(app.notebook.tabs()),'capture_sha256':before['sha256'],'decoded':before['decoded_presses'],'clipping':before['clip_max'],'no_db_claim':True},proof,indent=2)
        app.close()
    else:
        root=tk.Tk();App(root);root.mainloop()
