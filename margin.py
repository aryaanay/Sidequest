from localchat import LocalChat,EXE
from workspace import Workspace
import ctypes as c
from ctypes import wintypes as w
import re, queue, threading, tkinter as tk, winreg
from tkinter import messagebox
import os,time
from host import identify,Reader
from marks import Markers
from anchors import locate,selected,resolved
from store import Store, passage, source, normalize

user=c.windll.user32
user.SetProcessDPIAware()
user.GetForegroundWindow.restype=w.HWND
user.GetAncestor.restype=w.HWND
user.GetAncestor.argtypes=[w.HWND,w.UINT]
user.SetWindowRgn.argtypes=[w.HWND,w.HANDLE,w.BOOL]
c.windll.gdi32.CreateRoundRectRgn.restype=w.HANDLE

def desktop(hwnd):
    pid=w.DWORD()
    user.GetWindowThreadProcessId(w.HWND(hwnd),c.byref(pid))
    kernel=c.windll.kernel32
    kernel.OpenProcess.restype=w.HANDLE
    handle=kernel.OpenProcess(4096,False,pid.value)
    if not handle:return False
    try:
        path=c.create_unicode_buffer(2048)
        size=w.DWORD(len(path))
        if not kernel.QueryFullProcessImageNameW(w.HANDLE(handle),0,path,c.byref(size)):return False
        name=path.value.lower().replace(chr(92),'/')
        return '/windowsapps/openai.codex_' in name and name.endswith('/app/chatgpt.exe')
    finally:kernel.CloseHandle(w.HANDLE(handle))

def position(start,end,work,width,height):
    left,top,right,bottom=work
    x,y=end
    x0,x1=sorted((start[0],x))
    y0,y1=sorted((start[1],y))

    gap=44
    candidates=[(x1+gap,y-58),(x0-width-gap,y-58)]
    if x<start[0]:candidates.reverse()
    if y1-y0>16:
        if y1+gap+height<=bottom:return max(left,min(x-width//2,right-width)),y1+gap
        if y0-gap-height>=top:return max(left,min(x-width//2,right-width)),y0-gap-height
    clamp=lambda v,a,b:max(a,min(v,b))
    for px,py in candidates:
        if left<=px<=right-width:return px,clamp(py,top,bottom-height)
    py=y1+gap if bottom-y1>=y0-top else y0-gap-height
    return clamp(x-width//2,left,right-width),clamp(py,top,bottom-height)

class Monitor(c.Structure):
    _fields_=[("size",w.DWORD),("screen",w.RECT),("work",w.RECT),("flags",w.DWORD)]

def bounds(x,y):
    info=Monitor()
    info.size=c.sizeof(info)
    user.MonitorFromPoint.restype=w.HANDLE
    mon=user.MonitorFromPoint(w.POINT(x,y),2)
    if not user.GetMonitorInfoW(w.HANDLE(mon),c.byref(info)):
        return (0,0,user.GetSystemMetrics(0),user.GetSystemMetrics(1))
    r=info.work
    return r.left+6,r.top+6,r.right-6,r.bottom-6

def dark():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return not winreg.QueryValueEx(k,"AppsUseLightTheme")[0]
    except OSError: return True

def rounded(canvas,x,y,r,b,radius,fill):
    a=min(radius,(b-y)/2,(r-x)/2)
    points=[x+a,y,x+a,y,r-a,y,r-a,y,r,y,r,y+a,r,y+a,r,b-a,r,b-a,r,b,r-a,b,r-a,b,x+a,b,x+a,b,x,b,x,b-a,x,b-a,x,y+a,x,y+a,x,y]
    return canvas.create_polygon(points,smooth=True,splinesteps=24,fill=fill)

class App:
    def __init__(self,db=None,night=None):
        self.db=db
        self.root=t=tk.Tk()
        t.tk.call('tk','scaling',1.48)
        self.row=None
        self.busy=False; self.drafts={}
        self.local=None
        self.owner=None
        self.point=None
        self.viewport=1
        self.relink=None
        self.travel=queue.SimpleQueue()
        self.model="Open a saved Codex conversation"
        self.reader=Reader()
        self.scans=queue.SimpleQueue()
        self.scanning=self.pending=False
        self.seen=self.host=None
        @c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        def locate(hwnd,_):
            if user.IsWindowVisible(hwnd) and not user.IsIconic(hwnd) and desktop(hwnd):
                self.host=hwnd
                return False
            return True
        user.EnumWindows(locate,0)
        self.next_scan=0
        self.marks=Markers(self)
        self.mail=queue.Queue()
        self.hot=False
        self.mouse=False
        self.anchor=None
        self.width=min(426,t.winfo_screenwidth()-20)
        self.height=min(512,t.winfo_screenheight()-60)
        self.bg,self.ink,self.muted,self.soft,self.accent,self.on,self.field=(
            ('#0d0d0d','#f8f7f2','#b3b2ac','#252524','#f4f2eb','#121211','#1b1b1a') if (dark() if night is None else night)
            else ('#f8f7f2','#141412','#5b5b56','#eae9e3','#161615','#ffffff','#ffffff'))
        t.title("Sidequest")
        t.configure(bg=self.bg)
        t.overrideredirect(True)
        t.attributes('-topmost',True)
        t.geometry(f'{self.width}x{self.height}')
        t.bind('<Escape>',lambda e:self.hide())
        t.bind('<Alt-F4>',lambda e:self.quit())
        t.protocol("WM_DELETE_WINDOW",self.quit)
        self.header=tk.Frame(t,bg=self.bg)
        self.header.pack(fill='x',padx=16,pady=(15,8))
        self.logo=tk.Label(self.header,text='Sidequest',bg=self.bg,fg=self.ink,font=('Segoe UI Variable Display',14,'bold'),cursor='fleur')
        self.logo.pack(side='left')
        grip=tk.Canvas(self.header,width=25,height=32,bg=self.bg,highlightthickness=0)
        grip.pack(side='left',padx=3)
        for x in (8,15):
            for y in (9,16,23):
                grip.create_oval(x-1,y-1,x+2,y+2,fill=self.muted,outline='')
        for title,cmd in [('Quit',self.quit),('Hide',self.hide),('Saved',self.index)]:
            self.button(self.header,title,cmd).pack(side='right',padx=2)
        self.status=tk.Label(t,bg=self.bg,fg=self.muted,font=('Segoe UI',10),anchor='w',justify='left',wraplength=self.width-42)
        self.status.pack(fill='x',padx=21,pady=(0,10))
        self.drag=None
        def begin(event):
            if event.widget in (self.header,self.logo,grip,self.status) or (event.widget is t and event.y<100):
                self.drag=(event.x_root-t.winfo_x(),event.y_root-t.winfo_y())
        def motion(event):
            if self.drag:
                self.move(event.x_root-self.drag[0],event.y_root-self.drag[1])
        for handle in (self.header,self.logo,grip,self.status):handle.configure(cursor='fleur')
        t.bind('<ButtonPress-1>',begin,add='+')
        t.bind('<B1-Motion>',motion,add='+')
        t.bind('<ButtonRelease-1>',lambda e:setattr(self,'drag',None),add='+')
        self.body=tk.Frame(t,bg=self.bg)
        self.body.pack(fill='both',expand=True,padx=15,pady=(0,15))
        t.bind('<MouseWheel>',lambda e:self.log.yview_scroll(-int(e.delta/40),'units') if hasattr(self,'log') and self.log.winfo_exists() and e.widget!=getattr(self,'input',None) else None)
        self.index()
        self.move(t.winfo_screenwidth()-self.width-35,75)
        t.update_idletasks()
        hwnd=user.GetAncestor(t.winfo_id(),2)
        user.SetWindowRgn(hwnd,c.windll.gdi32.CreateRoundRectRgn(0,0,self.width+1,self.height+1,52,52),True)
        self.hotkeys=queue.SimpleQueue()
        self.listener=threading.Thread(target=self.listen,daemon=True)
        self.root.report_callback_exception=lambda kind,error,tb:self.status.config(text='Sidequest error. '+str(error)[:120])
        self.listener.start()
        self.poll()

    def switch(self,chat):
        if chat==self.owner:return
        self.marks.clear()
        self.clear()
        self.row=None
        self.relink=None
        self.owner=chat
        self.db=Store(chat) if chat else None
        self.model=chat.model if chat else 'Open a saved Codex conversation'
        self.index()

    def open_mark(self,row,anchor):
        if self.busy or not self.db:return
        if row not in self.db.all():return
        self.show(anchor)
        self.chat(row)

    def scan(self,pick=False):
        if self.scanning:
            if pick:self.pending=True
            return
        hwnd=self.host
        if not hwnd:return
        self.scanning=True
        before=self.owner
        db=self.db
        def run():
            try:
                rows=db.all() if db else []
                view=self.reader.read(hwnd,[row[1] for row in rows],pick)
                chat=identify(view)
                self.scans.put((hwnd,chat,view,rows if chat==before else [],pick))
            except Exception:
                self.scans.put((hwnd,None,{},[],pick))
        threading.Thread(target=run,daemon=True).start()

    def open_local(self):
        if self.busy:return
        if not EXE.exists():
            self.status.config(text='Install OpenCode using the setup steps on GitHub.')
            return
        if not self.local:self.local=Workspace(self)
        self.host=None
        self.switch(self.local.owner)
        self.local.win.deiconify()
        self.local.win.lift()
        self.local.entry.focus_force()
        self.hide()

    def local_window(self,h):
        return self.local and h and h==user.GetAncestor(self.local.win.winfo_id(),2)

    def update_host(self):
        foreground=user.GetForegroundWindow()
        if self.local_window(foreground):
            self.host=None
            self.seen=foreground
            self.marks.clear()
            if not self.busy:self.switch(self.local.owner)
        if foreground!=self.seen:
            self.seen=foreground
            if desktop(foreground):self.host=foreground
            elif foreground and not self.our_window(foreground):self.marks.clear()
        if self.host and (not user.IsWindow(self.host) or user.IsIconic(self.host)):
            self.host=None
            self.marks.clear()
            if not self.busy:self.switch(None)
        if self.busy:self.marks.clear()
        if not self.scans.empty():
            hwnd,chat,view,rows,pick=self.scans.get()
            self.scanning=False
            if hwnd==self.host and not self.busy:
                self.viewport=view.get("span",1)
                self.switch(chat)
                if chat and (foreground==hwnd or self.our_window(foreground)):
                    self.marks.draw(resolved(view,rows,self.db.pins()),rows)
                else:self.marks.clear()
                if pick and foreground==hwnd:
                    if not chat:
                        self.show(self.anchor)
                        self.index()
                        self.status.config(text='Cannot uniquely match this chat and model. No question sent.')
                    elif view.get('quote','').strip():
                        box=view['selection']
                        self.show((tuple(box[:2]),tuple(box[2:])))
                        self.clip(view['quote'],selected(view))
                    else:
                        self.sequence=user.GetClipboardSequenceNumber()
                        for key,flag in [(17,0),(67,0),(67,2),(17,2)]:user.keybd_event(key,0,flag,0)
                        self.root.after(65,self.capture)
            if self.pending and self.host:
                self.pending=False
                self.scan(True)
        now=time.monotonic()
        if now>self.next_scan and self.host and (foreground==self.host or self.our_window(foreground)):
            self.next_scan=now+(.42 if self.marks.layers else .85)
            self.scan()

    def our_window(self,hwnd):
        pid=w.DWORD()
        user.GetWindowThreadProcessId(w.HWND(hwnd),c.byref(pid))
        return pid.value==os.getpid()

    def listen(self):
        # Reserve the chord so that Q never reaches the host composer.
        if not user.RegisterHotKey(None,1,0x4005,81):
            self.hotkeys.put(None)
            return
        msg=w.MSG()
        try:
            while user.GetMessageW(c.byref(msg),None,0,0)>0:
                if msg.message==0x312:self.hotkeys.put(user.GetForegroundWindow())
        finally:
            user.UnregisterHotKey(None,1)

    def button(self,parent,text,fn,primary=False):
        cv=tk.Canvas(parent,width=28+len(text)*8,height=34,bg=parent['bg'],highlightthickness=0,cursor='hand2',takefocus=True)
        width=int(cv['width'])
        shape=rounded(cv,1,1,width-1,33,16,self.accent if primary else self.soft)
        cv.create_text(width/2,16,text=text,font=('Segoe UI',10,'bold'),fill=self.on if primary else self.ink)
        cv.bind('<Button-1>',lambda e:fn())
        cv.bind('<Return>',lambda e:fn())
        cv.bind('<space>',lambda e:fn())
        for event in ['<Enter>','<FocusIn>']: cv.bind(event,lambda e:cv.itemconfigure(shape,outline=self.muted))
        for event in ['<Leave>','<FocusOut>']: cv.bind(event,lambda e:cv.itemconfigure(shape,outline=''))
        return cv

    def move(self,x,y):
        t=self.root
        l,u,r,b=bounds(x,y)
        x=max(l,min(x,r-self.width))
        y=max(u,min(y,b-self.height))
        t.geometry(f'+{x}+{y}')

    def hide(self):
        self.root.withdraw()

    def quit(self):
        if self.busy or (self.local and self.local.busy):
            self.status.config(text='Waiting for a reply. You can hide Sidequest meanwhile.')
            return
        user.PostThreadMessageW(self.listener.native_id,0x12,0,0)
        self.reader.close()
        self.root.destroy()

    def clear(self):
        if self.row and self.input.winfo_exists():
            self.drafts[self.owner.id,self.row[0] or self.row[1]]=self.input.get('1.0','end-1c')
        for obj in self.body.winfo_children(): obj.destroy()
        self.status.config(text=('OpenCode / ' if isinstance(self.owner,LocalChat) else 'Codex / ' if self.owner else '')+self.model+('   /   '+self.owner.title[:29] if self.owner else ''))

    def scroll(self):
        self.log=tk.Canvas(self.body,bg=self.bg,highlightthickness=0)
        self.log.pack(fill='both',expand=True)
        self.log.bind('<Configure>',lambda e:self.log.configure(scrollregion=self.log.bbox('all')))

    def bubble(self,y,text,right=False,action=None):
        cv=self.log
        limit=self.width-44
        item=cv.create_text(0,0,text=text,anchor='nw',width=limit-57,font=('Segoe UI',11),fill=self.on if right else self.ink)
        x0,y0,x1,y1=cv.bbox(item)
        width=x1-x0+30
        left=limit-width if right else 5
        bottom=y+y1-y0+23
        shape=rounded(cv,left,y,left+width,bottom,19,self.accent if right else self.soft)
        cv.coords(item,left+15,y+10)
        cv.tag_raise(item)
        if action:
            for i in (shape,item):
                cv.tag_bind(i,'<Button-1>',lambda e:action())
                cv.tag_bind(i,'<Enter>',lambda e:cv.config(cursor='hand2'))
                cv.tag_bind(i,'<Leave>',lambda e:cv.config(cursor=''))
        return bottom+10

    def reanchor(self,row):
        self.relink=row
        self.status.config(text='Select the same words in the chat, then press Alt + Shift + Q.')

    def fraction(self,point):
        if 'turn' in point:
            i,j=point['turn']
            return (i+j/2)/max(1,len(self.local.items[self.local.idx]['turns']))
        old=point.get("span",self.viewport)
        ratio=self.viewport/old if old else 1
        return max(0,min(1,point["at"]*ratio)) if .25<ratio<1.05 else point["at"]

    def map(self,rows):
        pins=self.db.pins()
        width=self.width-32
        canvas=tk.Canvas(self.body,height=132,bg=self.bg,highlightthickness=0)
        canvas.pack(fill='x',pady=(0,7))
        rounded(canvas,1,1,width,131,20,self.field)
        mid=width//2
        canvas.create_line(mid,13,mid,119,fill=self.soft,width=3)
        for n in range(14):
            y=15+8*n
            canvas.create_line(mid-18,y,mid+(-6 if n%3==1 else 17),y,fill=self.muted,width=1)
        ordered=sorted((self.fraction(pins[k]),i) for i,(k,_,_) in enumerate(rows) if k in pins)
        if not ordered:
            canvas.create_text(mid+28,62,anchor='w',text='Open a saved thread\nand choose Reattach',fill=self.muted,font=('Segoe UI',9))
        if len(ordered)>10:
            canvas.configure(height=150,scrollregion=(0,0,width,28*len(ordered)))
            canvas.delete('all')
            canvas.bind('<MouseWheel>',lambda e:(canvas.yview_scroll(-1 if e.delta>0 else 1,'units'),'break')[1])
        for n,(at,i) in enumerate(ordered):
            row=rows[i]
            pct=min(1,max(0,at))
            y=13+106*pct
            side=1 if n%2 else -1
            if len(ordered)>10:
                y=12+(28*len(ordered)-24)*pct
                ly=14+28*n
            else:
                count=(len(ordered)+(1 if side<0 else 0))//2
                ly=66 if count==1 else 16+100*(n//2)/(count-1)
            x=mid+side*130
            tag='pin'+str(n)
            canvas.create_line(mid,y,mid+side*25,y,mid+side*38,ly,x,ly,fill=self.muted,smooth=True,width=1.5,tags=tag)
            canvas.create_oval(mid-4,y-4,mid+4,y+4,fill='#edae3d',outline=self.field,tags=tag)
            shape=rounded(canvas,x-60,ly-11,x+60,ly+11,11,self.soft)
            canvas.itemconfigure(shape,tags=tag)
            name=' '.join(row[1].split())
            name=name[:9]+('…' if len(name)>9 else '')
            canvas.create_text(x,ly,text=f'{pct:.0%}  {name}',font=('Segoe UI',9),fill=self.ink,tags=tag)
            canvas.tag_bind(tag,'<Button-1>',lambda e,r=row:self.jump(r,pins[r[0]]))
            canvas.tag_bind(tag,'<Enter>',lambda e:canvas.config(cursor='hand2'))
            canvas.tag_bind(tag,'<Leave>',lambda e:canvas.config(cursor=''))
        canvas.create_text(12,3,anchor='nw',text='',fill=self.muted)

    def jump(self,row,point):
        if not self.busy and isinstance(self.owner,LocalChat):
            self.local.win.deiconify()
            self.local.jump(row)
            return
        if self.busy or not self.host:return
        owner,hwnd=self.owner,self.host
        self.busy=True
        self.marks.clear()
        self.status.config(text='Finding the selected passage…')
        def worker():
            location=None
            try:
                target=point['at']
                for attempt in range(6):
                    view=self.reader.read(hwnd,[row[1]])
                    if identify(view)!=owner:break
                    match=locate(point,view.get('locations',[]))
                    if match:
                        hits=[h for h in view.get('hits',[]) if h[1]==match['num']]
                        if hits:
                            x,y=hits[0][3:5]
                            last=hits[-1]
                            location=((x,y),(last[3]+last[5],last[4]))
                            break
                        target=match['at'] if match['at']>=0 else self.fraction(point)
                    else:
                        target=(point['at'] if attempt==1 else self.fraction(point))+[0,0,-1,1,-2,2][attempt]*view.get('span',.02)
                    if target<0:continue
                    self.reader.read(hwnd,jump=min(1,target),expected=owner.title)
                    time.sleep(.42)
            except Exception:pass
            finally:self.travel.put((owner,row,location))
        threading.Thread(target=worker,daemon=True).start()

    def index(self):
        if self.busy:return
        self.clear()
        self.row=None
        self.relink=None
        rows=self.db.all() if self.db else []
        if rows:
            self.map(rows)
        else:
            tk.Label(self.body,text='Select a passage and press Alt + Shift + Q.',font=('Segoe UI',10),bg=self.bg,fg=self.muted).pack(pady=12)
        bar=tk.Frame(self.body,bg=self.bg)
        bar.pack(fill='x')
        self.button(bar,'OpenCode',self.open_local).pack(side='right')
        tk.Label(bar,text=f'Saved subchats   {len(rows)}',font=('Segoe UI',12,'bold'),bg=self.bg,fg=self.ink).pack(anchor='w',padx=5)
        search=tk.Entry(self.body,bg=self.soft,fg=self.ink,insertbackground=self.ink,font=('Segoe UI',11),relief='flat')
        if rows:
            tk.Label(self.body,text='Search passages and replies',font=('Segoe UI',9),bg=self.bg,fg=self.muted).pack(anchor='w',padx=6)
            search.pack(fill='x',ipady=6,padx=6,pady=(3,10))
        self.scroll()
        def draw(event=None):
            self.log.delete('all')
            y=4
            for row in rows:
                if search.get().casefold() not in str(row[1:]).casefold():continue
                label=row[2][0][0][:68]+'\n“'+row[1][:50]+'”  ·  '+str(len(row[2]))+(' reply' if len(row[2])==1 else ' replies')
                y=self.bubble(y,label,action=lambda r=row:self.chat(r))
            if not rows:self.bubble(y,'Your first subchat will appear here after Codex answers.')
            self.log.configure(scrollregion=self.log.bbox('all'))
            self.log.yview_moveto(0)
        search.bind('<KeyRelease>',draw)
        draw()

    def clip(self,text=None,point=None):
        if self.busy:return
        if not self.owner:
            self.status.config(text='Open a Codex conversation and press Alt + Shift + Q.')
            return
        try: q=passage(text if text is not None else self.root.clipboard_get(),self.owner)
        except (ValueError,tk.TclError) as e:
            self.index()
            self.status.config(text=str(e) if isinstance(e,ValueError) else 'Copy a passage from this chat first.')
            return
        pins=self.db.pins()
        matches=[r for r in self.db.all() if normalize(r[1])==normalize(q)]
        if self.relink:
            row=self.relink
            self.relink=None
            if row not in matches or not point:
                self.status.config(text="Select the original words to attach this thread.")
                return
            self.db.pin(row[0],point)
            if isinstance(self.owner,LocalChat):self.local.refresh()
        else:
            row=next((r for r in matches if point and locate(pins.get(r[0]),[point])),(None,q,[]))
        self.chat(row,point)
        if not point:self.status.config(text='No precise location available. Reselect the passage to attach a map pin.')

    def chat(self,row,point=None):
        if self.busy:return
        self.point=point or self.db.pins().get(row[0])
        self.clear()
        self.row=row
        key,q,h=row
        top=tk.Frame(self.body,bg=self.bg)
        top.pack(fill='x',pady=(0,9))
        if key:self.button(top,'Delete',self.remove).pack(side='right')
        tk.Label(top,text='“'+q[:106]+('…' if len(q)>106 else '')+'”',fg=self.accent,bg=self.bg,wraplength=self.width-235,justify='left',font=('Segoe UI',10,'italic')).pack(side='left')
        if key:
            links=tk.Frame(self.body,bg=self.bg)
            links.pack(fill='x')
            if self.point:self.button(links,'Go to passage',lambda:self.jump(row,self.point)).pack(side='left')
            self.button(links,'Reattach',lambda:self.reanchor(row)).pack(side='right')
        bottom=tk.Canvas(self.body,bg=self.bg,height=118,highlightthickness=0)
        bottom.pack(side='bottom',fill='x',pady=(6,0))
        rounded(bottom,1,1,self.width-31,117,22,self.field)
        self.input=tk.Text(bottom,wrap='word',font=('Segoe UI',11),bg=self.field,fg=self.ink,insertbackground=self.ink,relief='flat',height=2,undo=True)
        bottom.create_window(14,12,window=self.input,anchor='nw',width=self.width-62,height=52)
        self.input.insert('1.0',self.drafts.get((self.owner.id,key or q),''))
        if h:
            self.button(top,'Copy reply',lambda:self.copy(h[-1][1])).pack(side='right',padx=2)
        self.input.bind('<Return>',self.enter)
        self.send_button=self.button(bottom,'Ask  ↑',self.send,True)
        bottom.create_window(self.width-44,90,window=self.send_button,anchor='e')
        bottom.create_text(16,90,text='Shift + Enter   ·   New line',anchor='w',font=('Segoe UI',9),fill=self.muted)
        hint=tk.Label(bottom,text="Ask about this passage…",font=("Segoe UI",11),bg=self.field,fg=self.muted)
        def placeholder(event=None):
            if self.input.get("1.0","end-1c"):hint.place_forget()
            else:hint.place(x=15,y=12)
        hint.bind("<Button-1>",lambda e:self.input.focus_set())
        self.input.bind("<KeyRelease>",placeholder)
        self.input.bind("<<Paste>>",lambda e:self.root.after_idle(placeholder))
        placeholder()
        self.scroll()
        y=5
        if not h:y=self.bubble(y,'What would you like to know about this passage?')
        for question,answer in h:
            latest=y-4
            y=self.bubble(y,question,True)
            y=self.bubble(y,re.sub(r"\*\*([^*\n]+)\*\*",r"\1",answer) if "```" not in answer else answer)
        self.log.configure(scrollregion=self.log.bbox('all'))
        self.root.update_idletasks()
        self.log.yview_moveto(min(1,latest/max(y-10,1)) if h else 0)
        self.input.focus_force()

    def copy(self,text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status.config(text='Latest reply copied')

    def enter(self,event):
        if not event.state&1:
            self.send()
            return 'break'

    def remove(self):
        if not self.busy and messagebox.askyesno('Sidequest','Delete this local subchat and its replies?',parent=self.root):
            self.db.remove(self.row[0])
            if isinstance(self.owner,LocalChat):self.local.refresh()
            self.drafts.pop((self.owner.id,self.row[0] or self.row[1]),None)
            self.row=None
            self.index()

    def send(self):
        if self.busy:return
        question=self.input.get('1.0','end-1c').strip()
        if not question:return
        self.busy=True
        self.input.config(state='disabled')
        self.status.config(text='Waiting for reply…   /   '+self.model)
        host,store,row=self.host,self.db,self.row
        def worker():
            try:
                if isinstance(store.owner,LocalChat):
                    if host or self.local.owner!=store.owner:raise ValueError('Reopen the active local chat.')
                elif not host or user.IsIconic(host) or not desktop(host) or identify(self.reader.read(host))!=store.owner:
                    raise ValueError('Chat or model changed. Reopen the passage before asking.')
                self.mail.put(store.send(row,question,self.point))
            except Exception as exc:self.mail.put(exc)
        threading.Thread(target=worker,daemon=True).start()

    def show(self,anchor=None):
        t=self.root
        point=t.winfo_pointerxy()
        start,end=anchor or (point,point)
        self.move(*position(start,end,bounds(*end),self.width,self.height))
        t.deiconify()
        t.lift()
        t.focus_force()

    def poll(self):
        try:
            result=self.mail.get_nowait()
            self.busy=False
            self.input.config(state='normal')
            if isinstance(result,Exception):
                self.status.config(text='Could not save a reply. '+str(result)[:160])
            else:
                self.input.delete('1.0','end')
                self.model=result[1]
                self.chat(result[0])
                if isinstance(self.owner,LocalChat):self.local.refresh()
        except queue.Empty:pass
        if not self.travel.empty():
            owner,row,location=self.travel.get()
            self.busy=False
            if owner==self.owner:
                if location:
                    self.show(location)
                    self.chat(row)
                else:
                    self.show()
                    self.status.config(text='Could not verify the passage. Open the thread and choose Reattach.')
        self.update_host()
        pressed=bool(user.GetAsyncKeyState(1)&32768)
        if pressed!=self.mouse:
            self.mouse=pressed
            if pressed:
                self.anchor=None
                self.mouse_host=user.GetForegroundWindow()
                self.start=self.root.winfo_pointerxy() if desktop(self.mouse_host) else None
            elif self.start and self.mouse_host==user.GetForegroundWindow():
                self.anchor=(self.start,self.root.winfo_pointerxy())
        if not self.hot and not self.hotkeys.empty():
            self.original=self.hotkeys.get()
            if self.original is None:
                self.status.config(text="Alt + Shift + Q is already in use. Close the other app and restart Sidequest.")
            else:self.hot=True
        if self.hot and not any(user.GetAsyncKeyState(k)&32768 for k in (18,16,81)):
            self.hot=False
            if not self.busy and self.local_window(self.original) and self.original==user.GetForegroundWindow():
                self.host=None
                self.switch(self.local.owner)
                self.local.pick()
            elif not self.busy and desktop(self.original) and self.original==user.GetForegroundWindow():
                self.host=self.original
                self.scan(True)
            else:
                if not self.busy and not self.our_window(self.original):
                    self.host=None
                    self.switch(None)
                self.show()
        self.root.after(15,self.poll)

    def capture(self,retries=12):
        if self.original!=user.GetForegroundWindow():return
        changed=self.sequence!=user.GetClipboardSequenceNumber()
        if not changed and retries:
            self.root.after(45,lambda:self.capture(retries-1))
            return
        self.show(self.anchor)
        if changed:self.clip()
        elif not self.busy:
            self.index()
            self.status.config(text="Select a passage in ChatGPT and try again.")

if __name__=='__main__':
    try:
        mutex=c.windll.kernel32.CreateMutexW(None,False,'Local\\SidequestDesktopSingleton')
        if c.windll.kernel32.GetLastError()==183:
            user.MessageBoxW(None,'Sidequest is already open. Press Alt + Shift + Q to show it.','Sidequest',64)
            raise SystemExit
        app=App()
        try:app.root.mainloop()
        finally:app.reader.close()
    except Exception as exc:
        user.MessageBoxW(None,str(exc),'Sidequest could not start',16)






