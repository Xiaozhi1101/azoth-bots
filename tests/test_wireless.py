"""Offline packet and transport tests for the two Azoth interfaces."""
import unittest
from unittest.mock import patch
import support
import azoth, pixels


def device(radio, usage=0xff00):
    return dict(path=b'omni' if radio else b'usb',usage_page=usage,usage=1,
                interface_number=2 if radio else 1,
                product_string='ROG OMNI RECEIVER' if radio else 'ROG AZOTH')


class FakeHID:
    def __init__(self,online=True):
        self.online=online
        self.out=[]
        self.closed=False
    def open_path(self,path):self.path=path
    def close(self):self.closed=True
    def write(self,buf):
        self.out.append(buf)
        return len(buf)
    def read(self,length,timeout):
        answer=bytearray(self.out[-1])
        if answer[1]==0x12 and self.online:
            answer[9]=6
            answer[12:16]=bytes.fromhex('13000400')
        return bytes(answer if answer[0] else answer[1:])


class Wireless(unittest.TestCase):
    def test_priority_and_interface(self):
        available={0x1a83:[device(False)],0x1ace:[device(True),device(True,0xff01)]}
        with patch.object(azoth.hid,'enumerate',side_effect=lambda vid,pid:available[pid]):
            self.assertEqual(azoth.select_endpoint().label,'USB')
            available[0x1a83]=[]
            self.assertEqual(azoth.select_endpoint().label,'2.4G')
            available[0x1a83]=[device(False)]
            self.assertEqual(azoth.select_endpoint().label,'USB')
            available[0x1a83]=[]
            available[0x1ace]=[device(True,0xff01)]
            self.assertIsNone(azoth.select_endpoint())
            available[0x1ace]=[device(True),device(True)]
            with self.assertRaises(OSError):azoth.select_endpoint()

    def test_packets(self):
        for radio in [False,True]:
            for state in ['idle','work']:
                with self.subTest(radio=radio,state=state):
                    fake=FakeHID()
                    ep=azoth.Endpoint(b'device',radio)
                    frames=pixels.frames(('idle',state))
                    data=azoth.encode(frames)
                    with patch.object(azoth.hid,'device',return_value=fake):
                        azoth.upload(frames,endpoint=ep)
                    self.assertTrue(fake.closed)
                    for buf in fake.out:
                        self.assertEqual(len(buf),64 if radio else 65)
                        self.assertEqual(buf[0],2 if radio else 0)
                    reports=[b[1:] for b in fake.out if b[1]==0x61]
                    self.assertEqual(reports[0][:2],b'\x61\x01')
                    self.assertEqual(reports[-1][:2],b'\x61\x03')
                    n=int.from_bytes(reports[0][4:8],'little')
                    self.assertEqual(n,len(reports)-2)
                    chunks=reports[1:-1]
                    self.assertEqual([int.from_bytes(b[2:4],'little') for b in chunks],list(reversed(range(n))))
                    self.assertEqual(b''.join(b[4:] for b in chunks)[:len(data)],data)

    def test_receiver_without_keyboard(self):
        fake=FakeHID(False)
        with patch.object(azoth.hid,'device',return_value=fake):
            with self.assertRaises(OSError):
                azoth.upload(pixels.frames(('work','idle')),endpoint=azoth.Endpoint(b'omni',True))
        self.assertTrue(fake.closed)
        self.assertEqual([b[1] for b in fake.out],[0x12])

    def test_ignore_wrong_report_and_stale_chunk(self):
        class Receiver(FakeHID):
            def read(self,length,timeout):
                return self.responses.pop(0)
        h=Receiver()
        h.responses=[bytes([1,97,2,4,0]),bytes([2,97,2,5,0]),bytes([2,97,2,4,0])]
        link=azoth.Link(h,azoth.Endpoint(b'omni',True))
        self.assertEqual(link.send(bytes([97,2,4,0])),bytes([97,2,4,0]))
        self.assertFalse(h.responses)

    def test_lost_ack_resends_only_that_chunk(self):
        class Lossy(FakeHID):
            lose=1
            def read(self,length,timeout):
                last=self.out[-1]
                if last[1:3]==b'\x61\x02' and last[3:5]==b'\x05\x00' and self.out.count(last)<=self.lose:
                    return b''
                return super().read(length,timeout)
        frames=pixels.frames(('idle','idle'))
        for lose,sent in [(1,2),(9,3)]:
            fake=Lossy();fake.lose=lose
            with patch.object(azoth.hid,'device',return_value=fake):
                if lose==1:azoth.upload(frames,endpoint=azoth.Endpoint(b'omni',True))
                else:
                    with self.assertRaises(OSError):azoth.upload(frames,endpoint=azoth.Endpoint(b'omni',True))
            chunks=[bytes(b[3:5]) for b in fake.out if b[1:3]==b'\x61\x02']
            self.assertEqual(chunks.count(b'\x05\x00'),sent)
            self.assertEqual(chunks.count(b'\x06\x00'),1)
            self.assertTrue(fake.closed)

    def test_disconnect_then_restart_on_usb(self):
        class Dropped(FakeHID):
            def write(self,buf):
                if len(self.out)==4:raise OSError('disconnected')
                return super().write(buf)
        old,new=Dropped(),FakeHID()
        frames=pixels.frames(('work','done'))
        with patch.object(azoth.hid,'device',side_effect=[old,new]):
            with self.assertRaises(OSError):
                azoth.upload(frames,endpoint=azoth.Endpoint(b'omni',True))
            azoth.upload(frames,endpoint=azoth.Endpoint(b'usb'))
        self.assertTrue(old.closed and new.closed)
        self.assertEqual(new.out[0][:3],bytes([0,97,1]))
        self.assertEqual(new.out[-1][:3],bytes([0,97,3]))

if __name__=='__main__':unittest.main()
