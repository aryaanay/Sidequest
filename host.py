import json, os, re, sqlite3, subprocess, threading, time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from bridge import HOME, source
from store import normalize

@dataclass(frozen=True)
class Chat:
    id:str
    title:str
    model:str
    path:Path

def identify(view):
    title=view.get('title','').strip()
    match=re.match(r'GPT-(\d+(?:\.\d+)?)(?:\s+(Astra|Sol|Terra|Luna|Codex|Pro|Mini))?\b',view.get('model',''),re.I)
    if not title or not match:return None
    model='gpt-'+match[1]+('-'+match[2].lower() if match[2] else '')
    with closing(sqlite3.connect((HOME/'state_5.sqlite').as_uri()+'?mode=ro',uri=True,timeout=.6)) as db:
        rows=db.execute("""SELECT id,rollout_path,model FROM threads WHERE archived=0
            AND model_provider='openai' AND attached_thread_parent_id IS NULL
            AND (name=? OR ((name IS NULL OR name='') AND title=?))""",(title,title)).fetchall()
    choices=[]
    for tid,path,slug in rows:
        if not re.fullmatch('[a-f0-9-]{36}',tid) or not path:continue
        f=Path(path[4:] if path.startswith(chr(92)*2+"?"+chr(92)) else path).resolve()
        if not f.is_relative_to((HOME/'sessions').resolve()) or tid not in f.name:continue
        choices.append(Chat(tid,title,model,f))
    if len(choices)==1:return choices[0]
    if 1<len(choices)<=15:
        # Only disambiguate with a passage unique to one candidate.
        samples=[normalize(x) for x in view.get('samples',[]) if len(x)>36]
        found=set()
        for candidate in choices:
            if not candidate.path.is_file():return None
            messages=[normalize(m) for m in source(candidate.path)[1]]
            if any(x in m for x in samples for m in messages):found.add(candidate)
        if len(found)==1:return found.pop()
    return None

class Reader:
    def __init__(self):
        self.lock=threading.Lock()
        self.process=None
        self.closed=False
    def read(self,hwnd,quotes=(),pick=False,jump=-1,expected=""):
        with self.lock:
            if self.closed:return {}
            if not self.process or self.process.poll() is not None:
                exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
                self.process=subprocess.Popen([exe,'-NoProfile','-NonInteractive','-Command',Path(__file__).with_name('read.ps1').read_text(encoding='utf8')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8',creationflags=subprocess.CREATE_NO_WINDOW)
            proc=self.process
            timer=threading.Timer(6,proc.kill)
            timer.daemon=True
            timer.start()
            try:
                print(json.dumps(dict(h=hwnd,quotes=quotes,pick=pick,jump=jump,expected=expected)),file=proc.stdin,flush=True)
                return json.loads(proc.stdout.readline())
            finally:timer.cancel()
    def close(self):
        self.closed=True
        if self.process and self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=3)

