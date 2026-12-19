import tkinter as tk
import ctypes as c
from ctypes import wintypes as w

u=c.windll.user32

class Markers:
    def __init__(self,app):
        self.app=app
        self.layers=[]
        self.signature=None

    def clear(self):
        for layer in self.layers:layer.destroy()
        self.layers=[]
        self.signature=None

    def layer(self,x,y,width,height,color,badge=False):
        top=tk.Toplevel(self.app.root)
        top.title('Sidequest marker')
        top.withdraw()
        top.overrideredirect(True)
        top.configure(bg=color)
        top.geometry(f'{width}x{height}+{x}+{y}')
        top.attributes('-topmost',True)
        if not badge:top.attributes('-alpha',.29)
        top.update_idletasks()
        hwnd=u.GetAncestor(top.winfo_id(),2)
        style=u.GetWindowLongW(w.HWND(hwnd),-20)
        u.SetWindowLongW(w.HWND(hwnd),-20,style|0x08000000|0x80|(0 if badge else 0x80020))
        if badge:u.SetWindowRgn(hwnd,c.windll.gdi32.CreateRoundRectRgn(0,0,width+1,height+1,19,19),True)
        top.deiconify()
        self.layers.append(top)
        return top

    def draw(self,hits,rows):
        signature=(str(hits),[(r[0],len(r[2])) for r in rows])
        if self.signature==signature:return
        self.clear()
        self.signature=signature
        badges=[]
        for idx,k,line,x,y,width,height in hits[:60]:
            if idx>=len(rows):continue
            self.layer(x,y,width,height,'#ffbf35')
            if not line:
                badges.append((x,y,width,rows[idx]))
        occupied=set()
        for x,y,width,row in badges:
            bx=x+width+5
            by=y-9
            while (bx//30,by//21) in occupied:by+=22
            occupied.add((bx//30,by//21))
            top=self.layer(bx,by,32,22,'#ffd977',True)
            label=tk.Label(top,text='↩ '+str(len(row[2])),bg='#ffd977',fg='#15130e',font=('Segoe UI',9,'bold'),cursor='hand2')
            label.pack(fill='both',expand=True)
            label.bind('<Button-1>',lambda e,r=row,a=((x,y),(x+width,y)):self.app.open_mark(r,a))
