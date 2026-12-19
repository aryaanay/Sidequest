"""Private OpenCode CLI workspace. Only the explicit loopback provider is enabled."""
import hashlib, json, os, re, subprocess as sp, threading
from pathlib import Path
from dataclasses import dataclass

ROOT=Path(os.environ["LOCALAPPDATA"])/"Sidequest"/"OpenCode"
EXE=ROOT/"opencode.exe"
DIGEST="4731e1ebaa0bd111c0bc746c0e1336606f438a83a06d9ab727b8402810793ef7"
lock=threading.Lock()

@dataclass(frozen=True)
class LocalChat:
    id:str
    title:str
    model:str
    path:Path

def models():
    exe=Path(os.environ["LOCALAPPDATA"])/"Programs/Ollama/ollama.exe"
    if not exe.exists():return []
    result=sp.run([exe,'list'],capture_output=True,timeout=7,creationflags=sp.CREATE_NO_WINDOW,
                  env={'USERPROFILE':str(Path.home()),'OLLAMA_HOST':'127.0.0.1:11434','SystemRoot':os.environ['SystemRoot']})
    return [line.split()[0] for line in result.stdout.decode().splitlines()[1:]
            if line.split() and re.fullmatch(r'(qwen2\.5:1\.5b|qwen3-vl:2b|llama3\.2:1b|gemma3:1b)',line.split()[0])]

def run(model,prompt,parent=None,fork=False):
    if parent and not re.fullmatch(r'ses_[A-Za-z0-9]+',parent):raise ValueError('Invalid OpenCode session')
    if not EXE.is_file():raise RuntimeError('Run the OpenCode setup in the release first.')
    with EXE.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=DIGEST:raise RuntimeError('Unverified OpenCode binary')
    if model not in models():raise RuntimeError('Start Ollama and select an installed local model.')
    if not lock.acquire(False):raise RuntimeError('Wait for the current local reply.')
    try:
        home=ROOT/'workspace'
        home.mkdir(parents=True,exist_ok=True)
        env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','COMSPEC','WINDIR','PROCESSOR_ARCHITECTURE')}
        env.update(PATH=os.environ['SystemRoot']+'\\System32',HOME=str(home),USERPROFILE=str(home),APPDATA=str(home),LOCALAPPDATA=str(home),TEMP=str(home),TMP=str(home),OPENCODE_DISABLE_AUTOUPDATE='true',OPENCODE_DISABLE_DEFAULT_PLUGINS='true',OPENCODE_DISABLE_MODELS_FETCH='true',OPENCODE_DISABLE_PROJECT_CONFIG='true',OPENCODE_DISABLE_LSP_DOWNLOAD='true',HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',NO_PROXY='127.0.0.1,localhost')
        name='ollama/'+model
        cfg={"enabled_providers":["ollama"],"model":name,"small_model":name,"permission":{"*":"deny"},"provider":{"ollama":{"npm":"@ai-sdk/openai-compatible","name":"Ollama","options":{"baseURL":"http://127.0.0.1:11434/v1"},"models":{model:{"name":model,"limit":{"context":8192,"output":512}}}}}}
        path=home/'opencode.json'
        path.write_text(json.dumps(cfg),encoding='utf8')
        env['OPENCODE_CONFIG']=str(path)
        args=[EXE,'run','--standalone','--format','json','--model',name]
        if parent:args+=['--session',parent]
        if fork:args+=['--fork','--archived']
        if not parent:args+=['--title','Sidequest local']
        if len(prompt)>15000:raise ValueError('Local context too long. Start another side thread.')
        p=sp.run(args+['--',prompt],cwd=home,env=env,capture_output=True,timeout=150,creationflags=sp.CREATE_NO_WINDOW)
        events=[json.loads(x) for x in p.stdout.splitlines() if x.startswith(b'{')]
        parts=[e for e in events if e.get('type')=='text']
        if p.returncode or not parts:raise RuntimeError('OpenCode returned no text. Check Ollama and the selected model.')
        sid=parts[0]['sessionID']
        if not re.fullmatch(r'ses_[A-Za-z0-9]+',sid) or (parent and ((sid==parent)==fork)):
            raise RuntimeError('Unexpected OpenCode session. Reply discarded.')
        return sid,'\n'.join(e['part']['text'] for e in parts)
    finally:lock.release()

class Fork:
    def close(self):pass
    def ready(self,owner):
        self.owner=owner
        return owner.model
    def ask(self,model,prompt):
        return run(model,prompt,self.owner.id[3:],True)[1]

