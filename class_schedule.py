import json
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from uuid import uuid4

DAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
FILE = Path(__file__).with_name('schedule.json')


def validate(record, others):
    if not record['course'].strip() or record['day'] not in DAYS:
        raise ValueError('Enter a course and select a day.')
    for key in ('start', 'end'):
        if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', record[key]):
            raise ValueError('Use 24-hour time (HH:MM), e.g. 09:30.')
    if record['start'] >= record['end']:
        raise ValueError('End time must be after start time.')
    for item in others:
        if item['id'] != record['id'] and item['day'] == record['day'] and record['start'] < item['end'] and item['start'] < record['end']:
            raise ValueError('This class overlaps with ' + item['course'] + '.')


def load_schedule():
    try:
        data = json.loads(FILE.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return []
    if not isinstance(data, list):
        raise ValueError('Invalid schedule file.')
    ids = set()
    for item in data:
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) for k in ('id', 'course', 'day', 'start', 'end', 'room', 'teacher')) or not item['id'] or item['id'] in ids:
            raise ValueError('Invalid class record.')
        ids.add(item['id'])
        validate(item, data if all(isinstance(x, dict) and all(k in x for k in ('id','day','start','end','course')) for x in data) else [])
    return data


def save_schedule(data):
    tmp = FILE.with_suffix('.tmp')
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding='utf-8')
        os.replace(tmp, FILE)
    finally:
        if tmp.exists():
            tmp.unlink()


class ClassSchedule(tk.Frame):
    def __init__(self, parent, colors, window):
        super().__init__(parent, bg=colors['beige'], padx=24, pady=20)
        self.c = colors
        self.window = window
        self.records = []
        self.selected = None
        self.ready = False
        header = tk.Frame(self, bg=colors['beige'])
        header.pack(fill='x')
        tk.Label(header, text='Class Schedule', font=('Cooper Black', 21), bg=colors['beige'], fg=colors['wine']).pack(side='left')
        self.buttons = []
        for text, action in (('+ Add class', self.edit), ('Edit class', lambda: self.edit(True)), ('Delete class', self.delete)):
            b = ttk.Button(header, text=text, command=action, style='Soft.TButton')
            b.pack(side='right', padx=3)
            self.buttons.append(b)
        self.info = tk.Label(self, text='Your weekly timetable • Click a class to select it', bg=colors['beige'], fg=colors['muted'], font=('Times New Roman', 11))
        self.info.pack(anchor='w', pady=(8, 15))
        headings = tk.Frame(self, bg=colors['beige'])
        headings.pack(fill='x')
        for i, day in enumerate(DAYS):
            headings.grid_columnconfigure(i, weight=1, uniform='day')
            tk.Label(headings, text=day[:3], bg=colors['wine'], fg='white', pady=9, font=('Times New Roman', 11, 'bold')).grid(row=0,column=i,sticky='ew',padx=2)
        area = tk.Frame(self, bg=colors['beige'])
        area.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(area, bg=colors['beige'], highlightthickness=0)
        scroll = ttk.Scrollbar(area, orient='vertical', command=self.canvas.yview)
        scroll.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.board = tk.Frame(self.canvas, bg=colors['beige'])
        self.board_id = self.canvas.create_window((0,0), window=self.board, anchor='nw')
        self.board.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self.board_id, width=e.width))
        self.status = tk.Label(self, bg=colors['beige'], fg=colors['wine'], anchor='w')
        self.status.pack(fill='x', pady=8)

    def reload(self):
        self.selected = None
        try:
            self.records = load_schedule()
            self.ready = True
        except (OSError, ValueError, TypeError) as error:
            self.records = []
            self.ready = False
            messagebox.showerror('Schedule error', str(error), parent=self.window)
        self.render()

    def render(self):
        for child in self.board.winfo_children():
            child.destroy()
        for b in self.buttons:
            b.configure(state='normal' if self.ready else 'disabled')
        palette = (self.c['pink_light'], self.c['blue_light'], self.c['lavender'])
        for i, day in enumerate(DAYS):
            self.board.grid_columnconfigure(i, weight=1, uniform='day')
            col = tk.Frame(self.board, bg=self.c['cream'], padx=3, pady=5)
            col.grid(row=0,column=i,sticky='nsew',padx=2)
            items = sorted((x for x in self.records if x['day']==day), key=lambda x:x['start'])
            if not items:
                tk.Label(col,text='No classes',bg=self.c['cream'],fg=self.c['muted'],font=('Times New Roman',9)).pack(pady=12)
            for j, item in enumerate(items):
                active = item['id']==self.selected
                bg = self.c['wine_light'] if active else palette[j%len(palette)]
                text = f"{item['start']} – {item['end']}\n{item['course']}"
                if item['room']: text += '\n'+item['room']
                if item['teacher']: text += '\n'+item['teacher']
                b = tk.Button(col,text=text,bg=bg,fg='white' if active else self.c['text'],relief='flat',wraplength=95,justify='left',anchor='w',pady=8,command=lambda ident=item['id']: self.select(ident))
                b.pack(fill='x',pady=3)
        self.status.configure(text=f'{len(self.records)} classes per week' + (' • Class selected' if self.selected else '') if self.ready else 'Schedule could not be loaded. Existing data was not changed.')

    def select(self, ident):
        self.selected = ident
        self.render()

    def commit(self, records):
        try:
            save_schedule(records)
        except OSError as error:
            messagebox.showerror('Save error', str(error), parent=self.window)
            return False
        self.records = records
        self.selected = None
        self.render()
        return True

    def edit(self, editing=False):
        old = next((x for x in self.records if x['id']==self.selected), None) if editing else None
        if editing and old is None:
            messagebox.showwarning('Selection','Select a class first.',parent=self.window)
            return
        dialog = tk.Toplevel(self.window)
        dialog.title('Edit class' if editing else 'Add class')
        dialog.transient(self.window)
        dialog.grab_set()
        dialog.resizable(False,False)
        panel = ttk.Frame(dialog,padding=20)
        panel.pack(fill='both',expand=True)
        fields = [('course','Course name',''),('day','Day',DAYS[0]),('start','Start (HH:MM)','09:00'),('end','End (HH:MM)','10:00'),('room','Room (optional)',''),('teacher','Teacher (optional)','')]
        variables = {}
        for i,(key,label,default) in enumerate(fields):
            ttk.Label(panel,text=label).grid(row=i,column=0,sticky='w',padx=(0,12),pady=6)
            var = variables[key] = tk.StringVar(value=old[key] if old else default)
            widget = ttk.Combobox(panel,textvariable=var,values=DAYS,state='readonly',width=28) if key=='day' else ttk.Entry(panel,textvariable=var,width=30)
            widget.grid(row=i,column=1,sticky='ew',pady=6)
        def submit():
            record = {k:v.get().strip() for k,v in variables.items()}
            record['id'] = old['id'] if old else uuid4().hex
            try:
                validate(record,self.records)
            except ValueError as error:
                messagebox.showwarning('Check class',str(error),parent=dialog)
                return
            updated = [x for x in self.records if x['id']!=record['id']] + [record]
            if self.commit(updated): dialog.destroy()
        ttk.Button(panel,text='Save class',style='Soft.TButton',command=submit).grid(row=len(fields),column=1,sticky='e',pady=12)

    def delete(self):
        item = next((x for x in self.records if x['id']==self.selected),None)
        if item is None:
            messagebox.showwarning('Selection','Select a class first.',parent=self.window)
            return
        if messagebox.askyesno('Delete class',f"Delete {item['course']}?",parent=self.window):
            self.commit([x for x in self.records if x['id']!=item['id']])
