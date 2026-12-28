"""Passive Windows ChatGPT status, using the App's own local conversation metadata."""
import sqlite3
from contextlib import closing

# Observed on Windows 26.1218. The app refreshes a four-hour expiration
# for each new prompt. Only select the conversation key and numeric clock.
# Token values, messages and titles never enter Python.
WINDOW=4*3600
DISPLAY=300  # how long a finished reply stays on show, for every app
MARKERS="""
 SELECT json_extract(j.key,'$[#-1]'),json_extract(j.value,'$.expiresAtMs')
 FROM settings s,json_each(s.value) j
 WHERE s.key='chatgpt-conversation-resume-tokens-v1'
 AND json_valid(j.key) AND j.type='object'
"""
def read_only(file):
    return closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True,timeout=.08))

def markers(file):
    with read_only(file) as db:
        return {k:t/1000-WINDOW for k,t in db.execute(MARKERS)
                if isinstance(k,str) and len(k)==36 and isinstance(t,(int,float))}

def catalog(file,keys):
    with read_only(file) as db:
        db.execute('BEGIN')
        data={}
        for key in keys:
            row=db.execute("""SELECT source_updated_at FROM local_thread_catalog
                WHERE thread_id=? AND source_kind='chatgpt' AND missing_candidate=0
                ORDER BY source_updated_at DESC LIMIT 1""",(key,)).fetchone()
            if row and isinstance(row[0],(int,float)):data[key]=row[0]
        return data

class Desktop:
    def __init__(self,root):
        self.settings=root/'.codex-global-state.sqlite'
        self.db=root/'sqlite'/'codex.db'
        self.seen={}
        self.pending={}
        self.done_until=0
        self.started=False
        self.last_good=0
    def read(self,now,events):
        try:
            stamps=markers(self.settings)
            keys=self.pending.keys() | {k for k,t in stamps.items() if self.seen.get(k)!=t}
            updates=catalog(self.db,keys) if keys else {}
        except (sqlite3.Error,OSError,ValueError):
            if self.pending and now-self.last_good<10:return 'work'
            return 'unknown' if self.pending else None
        self.last_good=now
        return self.step(now,stamps,updates,events)
    def step(self,now,stamps,updates,events):
        """One independent record per conversation. A background window is never an end signal."""
        for k,start in stamps.items():
            if self.seen.get(k)==start:continue
            self.seen[k]=start
            age=now-start
            if age < -5 or age> (1200 if not self.started else 90):continue
            self.pending[k]=start
        self.started=True
        self.seen={k:t for k,t in self.seen.items() if k in stamps or k in self.pending}
        lost=False
        for key,start in list(self.pending.items()):
            timestamp,phase=events.get(hash(key.encode()),(0,None))
            updated=updates.get(key,0)
            # Never let an older response close a newer prompt in the same thread.
            if phase in ('active','streaming') and start<=timestamp and now-timestamp<35:
                continue
            if phase=='idle' and timestamp>start+.1:
                finished=timestamp
            elif updated>start+.2 and updated<=now+5:
                finished=updated
            elif now-start>=WINDOW:
                lost=True
                del self.pending[key]
                continue
            else:continue
            self.done_until=max(self.done_until,min(now,finished)+DISPLAY)
            del self.pending[key]
        if self.pending:return 'work'
        if lost:return 'unknown'
        if now<self.done_until:return 'done'
        return None
