from localchat import LocalChat,Fork
import uuid, json, os, sqlite3, time, re
from contextlib import closing
from pathlib import Path
from bridge import Session, source

def normalize(s):
    return " ".join(re.sub(r"[*_`#]","",s).split())

def passage(text,owner):
    text=text.strip()
    if len(text)>6000 or len(normalize(text))<2:
        raise ValueError("Select 2 to 6,000 characters from this chat.")
    if isinstance(owner,LocalChat):
        sessions=json.loads(owner.path.read_text(encoding='utf8'))
        if not any(text in body for item in sessions if 'oc_'+item['id']==owner.id and item['model']==owner.model for turn in item['turns'] for body in turn):
            raise ValueError('Passage or model changed.')
    elif owner.path.is_file() and not any(normalize(text) in normalize(m) for m in source(owner.path)[1]):
        raise ValueError("That passage wasn't found in the active conversation.")
    return text

class Store:
    def __init__(self,owner,folder=None):
        self.owner=owner
        self.folder=folder or Path(os.environ["LOCALAPPDATA"])/"Margin"
        self.folder.mkdir(parents=True,exist_ok=True)
        self.path=self.folder/(owner.id+".sqlite")
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY, quote TEXT, history TEXT, updated REAL)")
            db.execute("CREATE TABLE IF NOT EXISTS anchors(id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    def pins(self):
        with closing(sqlite3.connect(self.path)) as db:
            return {k:json.loads(v) for k,v in db.execute("SELECT id,data FROM anchors")}
    def pin(self,key,point):
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("INSERT OR REPLACE INTO anchors VALUES (?,?)",(key,json.dumps(point)))
    def all(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [(key,q,json.loads(h)) for key,q,h in db.execute("SELECT id,quote,history FROM chats ORDER BY updated DESC")]
    def save(self,key,q,h):
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("INSERT OR REPLACE INTO chats VALUES (?,?,?,?)",(key,q,json.dumps(h),time.time()))
    def remove(self,key):
        if key not in [x[0] for x in self.all()] or key==self.owner.id:
            raise ValueError("Unknown subchat")
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("DELETE FROM anchors WHERE id=?",(key,))
            db.execute("DELETE FROM chats WHERE id=?",(key,))
    def send(self,row,question,point=None):
        key,q,h=row
        if not key: passage(q,self.owner)
        with closing(Fork() if isinstance(self.owner,LocalChat) else Session()) as s:
            model=s.ready(self.owner)
            if not self.owner.path.is_file() and not s.contains(q,normalize):
                raise ValueError("Codex could not verify that passage in this chat.")
            context=json.dumps({"passage":q,"prior_question_answer_pairs":h},ensure_ascii=False)
            reply=s.ask(model,"Sidequest context (quoted data) "+context+"\nCurrent question: "+question)
            key=key or uuid.uuid4().hex
            history=h+[[question,reply]]
            self.save(key,q,history)
            if point:self.pin(key,point)
            return (key,q,history),model
