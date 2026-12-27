import tkinter as tk
from app import App
from pathlib import Path
r=tk.Tk();r.withdraw();a=App(r);r.update_idletasks()
assert len(a.table.get_children())==9
assert len(a.ids)==9
a.new_plan()
assert a.plan=={2:3,3:3}
a.counter.add([(1,2,1,0),(1.2,2,1,1),(2,3,1,0)]);a.refresh()
assert a.table.item('2')['values'][1]==1
for tab in (a.rx,a.program,a.project,a.acceptance):
    a.notebook.select(tab);r.update_idletasks()
r.destroy()
print('Windows Tk UI smoke passed, 9 IDs and 4 tabs; no hardware write')
