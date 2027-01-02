import unittest
from obd1and2.replay import ReplayClock


class Scheduler:
    def __init__(self):
        self.now=0
        self.next_id=0
        self.events={}

    def after(self,delay,callback):
        self.next_id+=1
        self.events[self.next_id]=(self.now+delay/1000,callback)
        return self.next_id

    def after_cancel(self,key):
        self.events.pop(key,None)

    def advance(self,seconds):
        end=self.now+seconds
        while self.events:
            key=min(self.events,key=lambda k:self.events[k][0])
            when,callback=self.events[key]
            if when>end:break
            del self.events[key]
            self.now=when
            callback()
        self.now=end


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.scheduler=Scheduler()
        self.clock=ReplayClock(self.scheduler,lambda:self.scheduler.now)
        self.seen=[]
        self.clock.start(lambda:iter([(0,'first'),(1000,'second'),(1000,'third')]),self.seen.append)

    def test_pause_preserves_remaining_delay(self):
        self.scheduler.advance(.4)
        self.clock.pause()
        self.scheduler.advance(20)
        self.assertEqual(self.seen,['first'])
        self.clock.play()
        self.scheduler.advance(.59)
        self.assertEqual(self.seen,['first'])
        self.scheduler.advance(.02)
        self.assertEqual(self.seen,['first','second'])

    def test_stop_cancels_and_play_restarts(self):
        self.scheduler.advance(.1)
        stale=next(iter(self.scheduler.events.values()))[1]
        self.clock.stop()
        stale()
        self.scheduler.advance(10)
        self.assertEqual(self.seen,['first'])
        self.clock.play()
        self.scheduler.advance(3)
        self.assertEqual(self.seen,['first','first','second','third'])
        self.assertEqual(self.clock.state,'stopped')

    def test_close_disallows_restart(self):
        self.clock.close()
        self.clock.play()
        self.scheduler.advance(5)
        self.assertEqual(self.seen,[])


if __name__=='__main__':
    unittest.main()
