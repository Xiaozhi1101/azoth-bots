"""No live hardware, app sessions or network access required."""
import json, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import support
from desktop_status import Desktop, WINDOW
import sources

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.d=Desktop(self.root)
        with patch.object(sources,'Sensor'):
            self.m=sources.Combined()

    def test_switch_during_reply(self):
        # Intervals from the App test, rebased and anonymized.
        step=self.d.step
        s={'a':1000}
        run=self.m.resolve
        self.assertEqual(run(1001,[('app','work')],'work',False,step(1001,s,{},{})),('work','work'))
        for t in (1006,1040,1065):
            self.assertEqual(run(t,[('codex','work')],'work',True,step(t,s,{},{})),('work','work'))
        self.assertEqual(run(1066,[('codex','work')],'work',True,step(1066,s,{'a':1065.46},{})),('done','work'))
        self.assertEqual(run(1367,[('codex','work')],'work',True,step(1367,s,{},{})),('idle','work'))

    def test_no_visible_window(self):
        for t in (1001,1040,1100):
            self.assertEqual(self.m.resolve(t,[],'wait',None,self.d.step(t,{'a':1000},{},{})),('work','wait'))
        event={hash(b'a'):(1101,'idle')}
        self.assertEqual(self.m.resolve(1102,[],'work',None,self.d.step(1102,{}, {},event)),('done','work'))

    def test_simultaneous_conversations(self):
        step=self.d.step
        starts={'a':1000,'b':1001}
        self.assertEqual(step(1002,starts,{},{}),'work')
        self.assertEqual(step(1005,starts,{'a':1004},{}),'work')
        self.assertEqual(step(1010,starts,{'b':1009},{}),'done')
        self.assertEqual(step(1012,{'a':1011},{'a':1004},{hash(b'a'):(1008,'idle')}),'work')
        self.assertEqual(step(1030,{'a':1011},{'a':1029},{hash(b'a'):(1029,'streaming')}),'work')
        self.assertEqual(step(1040,{'a':1011},{},{hash(b'a'):(1039,'idle')}),'done')

    def test_database_and_restart(self):
        key='a'*36
        self.d.db.parent.mkdir()
        data={json.dumps(['scope',key]):{'expiresAtMs':(1000+WINDOW)*1000}}
        with closing(sqlite3.connect(self.d.settings)) as db:
            db.execute('create table settings(key,value)')
            db.execute("insert into settings values('chatgpt-conversation-resume-tokens-v1',?)",(json.dumps(data),))
            db.commit()
        with closing(sqlite3.connect(self.d.db)) as db:
            db.execute('create table local_thread_catalog(thread_id,source_kind,missing_candidate,source_updated_at)')
            db.execute("insert into local_thread_catalog values(?,'vscode',0,1008)",(key,))
            db.commit()
            self.assertEqual(self.d.read(1058,{}),'work')
            with patch('desktop_status.catalog',side_effect=sqlite3.OperationalError()):
                self.assertEqual(self.d.read(1060,{}),'work')
            db.execute("insert into local_thread_catalog values(?,'chatgpt',0,1065)",(key,))
            db.commit()
            self.assertEqual(self.d.read(1066,{}),'done')
            self.assertIsNone(Desktop(self.root).read(1366,{}))

    def test_app_route_formats(self):
        with patch.object(sources,'ROOT',self.root), closing(sqlite3.connect(self.d.settings)) as db:
            db.execute('create table settings(key,value)')
            for route,expected in [('/local/x',True),({'route':'/local/x','row':{}},True),
                                   ({'route':'/chatgpt/x'},False),({},None)]:
                db.execute('delete from settings')
                db.execute("insert into settings values('desktop-last-route-v1',?)",(json.dumps(route),))
                db.commit()
                self.assertIs(sources.local_route(),expected)
        self.assertEqual(self.m.resolve(1000,[('app','work')],'wait',True),('idle','wait'))

if __name__=='__main__':unittest.main(verbosity=2)
