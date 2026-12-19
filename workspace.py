import json, queue, threading, tkinter as tk
from localchat import ROOT,LocalChat,run,models

class Workspace:
    def __init__(self,app):
        self.app=app
        self.path=ROOT/'sessions.json'
        self.items=json.loads(self.path.read_text(encoding='utf8')) if self.path.exists() else []
        self.win=w=tk.Toplevel(app.root)
        w.title('OpenCode  •  Sidequest')
        w.geometry('790x650+100+100')
        w.minsize(620,440)
        w.protocol('WM_DELETE_WINDOW',w.withdraw)
        w.configure(bg=app.bg)
        self.busy=False
        self.results=queue.SimpleQueue()
        self.owner=None
        def label(parent,text):
            return tk.Label(parent,text=text,bg=app.bg,fg=app.ink,font=('Segoe UI',12,'bold'))
        top=tk.Frame(w,bg=app.bg)
        top.pack(fill='x',padx=24,pady=18)
        label(top,'OpenCode   /   Ollama').pack(side='left')
        app.button(top,'New chat',self.new).pack(side='right')
        self.model=tk.StringVar(w)
        self.options=models()
        if not self.options:
            w.destroy()
            raise RuntimeError('Start Ollama with qwen2.5:1.5b installed.')
        self.menu=tk.OptionMenu(top,self.model,*self.options,command=self.changed)
        self.menu.configure(bg=app.soft,fg=app.ink,relief='flat',highlightthickness=0)
        self.menu.pack(side='right',padx=12)
        self.list=tk.Listbox(w,width=20,relief='flat',highlightthickness=0,bg=app.field,fg=app.ink,selectbackground=app.accent,selectforeground=app.on,exportselection=False,font=('Segoe UI',11))
        self.list.pack(side='left',fill='y',padx=(16,0),pady=(0,16))
        self.list.bind('<<ListboxSelect>>',self.change)
        self.note=label(w,'')
        self.note.configure(font=('Segoe UI',10),fg=app.muted,wraplength=400)
        self.note.pack(side='bottom',pady=10)
        area=tk.Frame(w,bg=app.field)
        area.pack(side='bottom',fill='x',padx=20)
        app.button(area,'Send',self.send,True).pack(side='right',padx=8)
        self.entry=tk.Text(area,height=3,wrap='word',bg=app.field,fg=app.ink,insertbackground=app.ink,font=('Segoe UI',12),relief='flat',padx=10,pady=10)
        self.entry.pack(fill='x',expand=True)
        self.entry.bind('<Return>',self.enter)
        self.text=tk.Text(w,wrap='word',padx=14,pady=10,bg=app.bg,fg=app.ink,selectbackground='#cb9e47',relief='flat',font=('Segoe UI',12),exportselection=False)
        self.text.pack(fill='both',expand=True,padx=14)
        self.text.tag_config('head',foreground=app.muted,font=('Segoe UI',10,'bold'))
        self.text.tag_config('pin',background='#ffdb87',foreground='#171410',underline=True)
        self.text.tag_bind('pin','<Button-1>',self.click)
        self.text.tag_config('counter',foreground=app.accent,font=('Segoe UI',10,'bold'))
        self.text.tag_bind('counter','<Button-1>',self.click)
        self.idx=None
        self.drafts={}
        self.load(0 if self.items else None)
        self.poll()

    def persist(self):
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.items),encoding='utf8')
        tmp.replace(self.path)

    def changed(self,*_):
        if self.idx is not None:
            self.items[self.idx]['model']=self.model.get()
            self.persist()
        self.bind_owner()

    def app_foreground(self):
        import ctypes
        return ctypes.windll.user32.GetForegroundWindow()

    def bind_owner(self):
        self.owner=None
        if self.idx is not None:
            data=self.items[self.idx]
            import re
            if not re.fullmatch(r'ses_[A-Za-z0-9]+',data['id']):raise ValueError('Invalid local session')
            self.owner=LocalChat('oc_'+data['id'],data['title'],self.model.get(),self.path)
        if not self.app.busy and (self.app.host is None or self.app.local_window(self.app_foreground())):
            self.app.switch(self.owner)
        self.refresh()

    def load(self,idx):
        self.drafts[self.idx]=self.entry.get('1.0','end-1c')
        self.idx=idx
        self.entry.delete('1.0','end')
        self.entry.insert('1.0',self.drafts.get(idx,''))
        self.list.delete(0,'end')
        for item in self.items:self.list.insert('end',item['title'])
        if idx is not None:self.list.selection_set(idx)
        self.model.set(self.items[idx]['model'] if idx is not None else self.options[0])
        self.note.config(text='Local only    ·    Select text and press Alt + Shift + Q')
        self.bind_owner()
        self.text.see('end')

    def new(self):
        if not self.busy:self.load(None)
    def change(self,e):
        if not self.busy and self.list.curselection():self.load(self.list.curselection()[0])
    def refresh(self):
        t=self.text
        t.config(state='normal')
        t.delete('1.0','end')
        self.links={}
        if self.owner:
            from store import Store
            db=Store(self.owner)
            pins=db.pins()
            self.rows=db.all()
            for i,(q,a) in enumerate(self.items[self.idx]['turns']):
                for j,(who,body) in enumerate([('You',q),('OpenCode',a)]):
                    t.insert('end',who+'\n','head')
                    start=t.index('end-1c')
                    t.insert('end',body+'\n')
                    for row in self.rows:
                        p=pins.get(row[0],{})
                        if p.get('turn')!=[i,j]:continue
                        offset=p['offset']
                        if body[offset:offset+len(row[1])]!=row[1]:continue
                        tag='id'+row[0]
                        self.links[tag]=row
                        for name in ('pin',tag):t.tag_add(name,start+' + %d chars'%offset,start+' + %d chars'%(offset+len(row[1])))
                        t.insert('end','↩ '+str(len(row[2]))+(' reply   ' if len(row[2])==1 else ' replies   '),('counter',tag))
                    t.tag_add('body%d_%d'%(i,j),start,start+' + %d chars'%len(body))
                    t.insert('end','\n')
        else:t.insert('end','Start a local conversation. Your first reply creates an OpenCode session.')
        t.config(state='disabled')

    def click(self,e):
        for tag in self.text.tag_names('@%d,%d'%(e.x,e.y)):
            if tag in self.links:
                self.app.show()
                self.app.chat(self.links[tag])
                return 'break'

    def pick(self):
        t=self.text
        pos=t.bbox('sel.first') if t.tag_ranges('sel') else None
        anchor=None
        if pos:
            x,y,w,h=pos
            x+=t.winfo_rootx()
            y+=t.winfo_rooty()
            anchor=((x,y),(x+w,y+h))
        self.app.show(anchor)
        if not self.owner or not t.tag_ranges('sel'):
            self.app.index()
            return
        start,end=t.tag_ranges('sel')
        for tag in t.tag_names(start):
            if not tag.startswith('body'):continue
            left,right=t.tag_ranges(tag)
            if t.compare(end,'>',right):break
            raw=t.get(start,end)
            q=raw.strip()
            offset=len(t.get(left,start))+len(raw)-len(raw.lstrip())
            turn=list(map(int,tag[4:].split('_')))
            p=dict(turn=turn,offset=offset,at=(turn[0]+turn[1]/2)/len(self.items[self.idx]['turns']))
            self.app.clip(q,p)
            return
        self.app.status.config(text='Select text within one message.')

    def jump(self,row):
        tag='id'+row[0]
        if self.text.tag_ranges(tag):
            self.text.see(tag+'.first')
            self.app.chat(row)

    def enter(self,e):
        if not e.state&1:
            self.send()
            return 'break'
    def send(self):
        prompt=self.entry.get('1.0','end-1c').strip()
        if self.busy or not prompt:return
        self.busy=True
        self.note.config(text='Waiting for local OpenCode…')
        for obj in (self.menu,self.entry,self.list):obj.config(state='disabled')
        model=self.model.get()
        parent=self.items[self.idx]['id'] if self.owner else None
        def work():
            try:self.results.put(run(model,prompt,parent))
            except Exception as exc:self.results.put(exc)
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        if not self.results.empty():
            result=self.results.get()
            self.busy=False
            for obj in (self.menu,self.entry,self.list):obj.config(state='normal')
            if isinstance(result,Exception):self.note.config(text=str(result)[:130])
            else:
                sid,a=result
                q=self.entry.get('1.0','end-1c').strip()
                if not self.owner:
                    self.idx=len(self.items)
                    self.items.append(dict(id=sid,title=q[:32],model=self.model.get(),turns=[]))
                    self.drafts.pop(None,None)
                self.items[self.idx]['turns'].append([q,a])
                self.entry.delete('1.0','end')
                self.persist()
                self.load(self.idx)
        self.win.after(100,self.poll)
