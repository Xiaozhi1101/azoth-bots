"""Local state sources. Do not log any chat content, URL, title, or account data."""
import json, sqlite3, time, subprocess, threading, contextlib, os, sys, datetime, re
from pathlib import Path
from desktop_status import Desktop, DISPLAY

ROOT=Path.home()/'.codex'
# In the packaged program, helper files are in PyInstaller's folder.
BASE=Path(getattr(sys,'_MEIPASS',None) or Path(__file__).resolve().parent)
PRIORITY=['approve','wait','work','error','done','stop','idle','unknown']
def combine(states):
    return min(states,key=PRIORITY.index,default='unknown')

@contextlib.contextmanager
def readonly(file):
    with contextlib.closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True,timeout=.2)) as db:
        db.execute('pragma query_only=on')
        yield db

class Questions:
    """Incremental request markers only. Skip tool output, prompts and large records."""
    def __init__(self):
        self.sessions={}
    def check(self,path,turn,offset):
        path=Path(path).resolve()
        if not path.is_relative_to((ROOT/'sessions').resolve()) or path.suffix!='.jsonl':
            return False
        try:
            pos,waiting=self.sessions.get(turn,(offset or 0,False))
            size=path.stat().st_size
            if pos==size:return waiting
            if size<pos:pos,waiting=0,False
            with path.open('rb') as f:
                f.seek(pos)
                while line:=f.readline():
                    if not line.endswith(b'\n'): break
                    pos+=len(line)
                    if not any(s in line for s in (b'request_user_input',b'send_user_message_question_reply',b'"user_input_requested"',b'"user_input_received"',b'"task_started"')):continue
                    try:a=json.loads(line)['payload']
                    except (ValueError,KeyError,TypeError):continue
                    if a.get('type') in ('task_started','user_input_received'):waiting=False
                    if a.get('type')=='user_input_requested' or (a.get('type')=='function_call' and a.get('name') in ('request_user_input','request_user_input_async')):waiting=True
                    if a.get('role')=='user' and b'<send_user_message_question_reply>' in line:waiting=False
            self.sessions[turn]=pos,waiting
            return waiting
        except OSError:return False

class Codex:
    def __init__(self):
        self.q=Questions()
    def status(self,now):
        try:
            with readonly(ROOT/'thread_history_1.sqlite') as db, readonly(ROOT/'state_5.sqlite') as index:
                rows=db.execute("""SELECT thread_id,turn_id,status,completed_at,rollout_byte_offset
                    FROM thread_turns WHERE started_at>? OR completed_at>?
                    ORDER BY started_at DESC,rollout_ordinal DESC""",(now-86400,now-DISPLAY)).fetchall()
                seen=set()
                states=[]
                for tid,turn,status,end,offset in rows:
                    if tid in seen:continue
                    seen.add(tid)
                    info=index.execute("""SELECT rollout_path, updated_at FROM threads WHERE id=? AND archived=0
                              AND coalesce(thread_source,'user')='user' AND source IN ('vscode','cli')""",(tid,)).fetchone()
                    if not info:continue
                    path,updated=info
                    if status=='inProgress' and updated>now-3600:
                        states.append('wait' if self.q.check(path,turn,offset) else 'work')
                    elif end and now-end< (30 if status=='interrupted' else DISPLAY):
                        states.append({'failed':'error','interrupted':'stop','completed':'done'}.get(status,'idle'))
                return combine(states or ['idle'])
        except (OSError,sqlite3.Error):return 'unknown'

class Sensor:
    def __init__(self):
        self.proc=None
        self.data=(0,'')
        self.exit=threading.Event()
        threading.Thread(target=self.run,daemon=True).start()
    def run(self):
        while not self.exit.is_set():
            try:
                with subprocess.Popen([str(BASE/'Controls.exe'),'watch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          creationflags=subprocess.CREATE_NO_WINDOW,text=True) as p:
                    self.proc=p
                    while not self.exit.is_set():
                        line=p.stdout.readline()
                        if not line:break
                        self.data=time.time(),line.strip()
                        if self.exit.wait(1.1):break
                        p.stdin.write('\n')
                        p.stdin.flush()
                    p.stdin.close()
            except OSError:pass
            self.exit.wait(2)
    def sample(self,now):
        ts,data=self.data
        if now-ts>10:
            if ts and self.proc and self.proc.poll() is None:
                self.proc.kill()
                self.data=(now,'')
            return []
        return [part.split('=') for part in data.split() if '=' in part]
    def close(self):
        self.exit.set()
        if self.proc and self.proc.poll() is None:self.proc.kill()


def local_route():
    try:
        with readonly(ROOT/'.codex-global-state.sqlite') as d:
            row=d.execute("select value from settings where key='desktop-last-route-v1' limit 1").fetchone()
        if row:
            route=json.loads(row[0])
            if isinstance(route,dict):route=route.get('route')
            if not isinstance(route,str):return None
            return route.startswith(('/local/','/remote/','/cloud/'))
    except (sqlite3.Error,OSError,ValueError,AttributeError):pass
    return None

class ChatActivity:
    """Optional fallback for ordinary ChatGPT async jobs, e.g. image generation.
    Only accept explicit active/streaming events with fresh timestamps.
    """
    def __init__(self):
        self.offsets={}
        self.active={}
        self.events={}
        self.last=0
        self.logdir=next(Path(os.environ['LOCALAPPDATA']).glob(
            'Packages/OpenAI.Codex_*/LocalCache/Local/Codex/Logs'),None)
    def feed(self,line,now):
        if b'chatgpt_conversation_refetch_completed ' not in line:return
        event=re.search(rb'\bstatusAfter=(\w+)',line)
        convo=re.search(rb'\bconversationId=([a-zA-Z0-9-]+)',line)
        if not event or not convo:return
        try:ts=datetime.datetime.fromisoformat(line[:24].decode('ascii')).timestamp()
        except ValueError:return
        if not 0<=now-ts<=35:return
        key=hash(convo[1])
        if ts<self.events.get(key,(0,None))[0]:return
        self.events[key]=ts,event[1].decode('ascii','ignore')
        if event[1] in (b'active',b'streaming'):self.active[key]=ts
        elif event[1]==b'idle':self.active.pop(key,None)
    def busy(self,now):
        if not self.logdir:return False
        if now-self.last>=.6:
            self.last=now
            self.events={k:v for k,v in self.events.items() if now-v[0]<=35}
            self.active={k:t for k,t in self.active.items() if now-t<=35}
            folder=self.logdir/time.strftime('%Y/%m/%d',time.gmtime(now))
            for file in folder.glob('codex-desktop-*.log'):
                try:
                    meta=file.stat()
                    if now-meta.st_mtime>40:continue
                    pos=self.offsets.get(file,0)
                    if meta.st_size==pos:continue
                    if pos>meta.st_size:pos=0
                    with file.open('rb') as f:
                        f.seek(max(pos,meta.st_size-65536))
                        while line:=f.readline():
                            if not line.endswith(b'\n'):break
                            self.feed(line,now)
                            self.offsets[file]=f.tell()
                except OSError:continue
        return bool(self.active)

class Combined:
    def __init__(self):
        self.sense=Sensor()
        self.codex=Codex()
        self.activity=ChatActivity()
        self.desktop=Desktop(ROOT)
        self.last_active=0
        self.last_result='idle'
        self.last_display='idle'
    def read(self):
        now=time.time()
        windows=self.sense.sample(now)
        if self.activity.busy(now):
            windows.append(('async','work'))
        desktop=self.desktop.read(now,self.activity.events)
        return self.resolve(now,windows,self.codex.status(now),local_route(),desktop)
    def resolve(self,now,windows,codex,local,desktop=None):
        gpt=[]
        for name,state in windows:
            if name=='codex' or (name=='app' and local and not any(n=='codex' for n,_ in windows)):
                if state in ('wait','approve') or (state=='work' and codex in ('unknown','idle')):
                    codex=state
            elif name in ('web','app','async'):
                if state=='retry': state='error' if self.last_active and now-self.last_active<10 else 'idle'
                gpt.append(state)
        if desktop is not None:gpt.append(desktop)
        g=combine(gpt)
        if g=='done':
            self.last_active=0
            self.last_result='done'
        if g in ('approve','work','wait'):
            self.last_active=now
            self.last_result='done'
        elif g=='error':
            self.last_active=now
            self.last_result='error'
        elif g=='idle' and self.last_active and now-self.last_active<DISPLAY:
            g=self.last_result
        elif g=='unknown':
            if self.last_active and now-self.last_active<3:
                g=self.last_display
            elif self.last_active and self.last_display in ('work','wait','approve','unknown'):
                g='unknown'
            elif windows:
                g='idle'
        self.last_display=g
        return (g,codex)
