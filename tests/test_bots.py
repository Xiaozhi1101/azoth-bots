import unittest, tempfile, sqlite3, json, itertools, struct
from pathlib import Path
from unittest.mock import patch
import support
import sources, pixels, azoth

class Tests(unittest.TestCase):
    def setUp(self):
        with patch.object(sources,'Sensor'):
            self.m=sources.Combined()
    def test_two_apps(self):
        run=self.m.resolve
        self.assertEqual(run(100,[('codex','work')],'work',True),('idle','work'))
        self.assertEqual(run(104,[('app','work')],'wait',False),('work','wait'))
        self.assertEqual(run(110,[('app','idle')],'work',False),('done','work'))
        self.assertEqual(run(405,[('app','idle')],'idle',False),('idle','idle'))
    def test_web(self):
        run=self.m.resolve
        self.assertEqual(run(100,[('web','work'),('codex','work')],'work',True),('work','work'))
        self.assertEqual(run(106,[('web','idle'),('codex','approve')],'work',True),('done','approve'))
        self.assertEqual(run(110,[('web','wait')],'done',True),('wait','done'))
    def test_turns(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(sources,'ROOT',Path(tmp)):
            base=Path(tmp)
            (base/'sessions').mkdir()
            log=base/'sessions'/'fixture.jsonl'
            log.write_text('{"payload":{"type":"function_call","name":"request_user_input_async"}}\n')
            with sqlite3.connect(base/'state_5.sqlite') as d:
                d.execute('CREATE TABLE threads(id,archived,source,thread_source,rollout_path,updated_at)')
                d.execute('insert into threads values(1,0,"vscode","user",?,1000)',(str(log),))
            d.close()
            with sqlite3.connect(base/'thread_history_1.sqlite') as d:
                d.execute('CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal,rollout_byte_offset)')
                d.execute('insert into thread_turns values(1,2,"inProgress",1000,null,3,0)')
                d.commit()
                c=self.m.codex
                self.assertEqual(c.status(1001),'wait')
                with log.open('a') as f:f.write('{"payload":{"role":"user","content":"<send_user_message_question_reply>"}}\n')
                self.assertEqual(c.status(1005),'work')
                for state,result in [('completed','done'),('interrupted','stop'),('failed','error')]:
                    d.execute('update thread_turns set status=?,completed_at=1010',(state,))
                    d.commit()
                    self.assertEqual(c.status(1012),result)
                    self.assertEqual(c.status(1311),'idle')
            d.close()
    def test_pixels(self):
        for pair in itertools.product(pixels.SCREEN,repeat=2):
            frames=pixels.frames(pair)
            raw=azoth.encode(frames)
            self.assertEqual(len(raw),2+6658*len(frames))
            self.assertEqual(struct.unpack('<H',raw[:2])[0],len(frames))
            for i,frame in enumerate(frames):
                a=2+2*len(frames)+6656*i
                decoded=bytes(v for b in raw[a:a+6656] for v in (b&15,b>>4))
                self.assertEqual(decoded,bytes(v>>4 for v in frame.tobytes()))
if __name__=='__main__':unittest.main(verbosity=2)
