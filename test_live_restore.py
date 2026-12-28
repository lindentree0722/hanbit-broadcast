import unittest
from objective_clock import LiveObjectives

class Restore(unittest.TestCase):
    def test_live_only(self):
        live = LiveObjectives()
        live.project(1,1300,dict(vision=dict(dragon=80,baron=120),dragons=[['Air'],[]]))
        blank = dict(timers={})
        self.assertEqual(live.project(1,1280,blank),blank)
        self.assertEqual(live.project(1,1310,blank),dict(firstDone=True,timers={'용':70,'바론':110},dragons=[['Air'],[]]))
        self.assertFalse(live.project(1,1420,blank)['timers'])
        self.assertEqual(live.project(2,1310,blank),blank)

    def test_tick(self):
        from objective_clock import at_tick
        values = dict(grubs=230,dragon=49)
        self.assertEqual(at_tick(values,251,252),dict(grubs=229,dragon=48))
        self.assertEqual(at_tick(values,251,251),values)

    def test_reset(self):
        from scoreboard import BroadcastServer
        s = BroadcastServer(port=0)
        self.addCleanup(s.http.server_close)
        old = s.state.generation()
        s.reset_match(True)
        self.assertGreater(s.state.generation(),old)
        self.assertFalse(s.state.snapshot()['waiting'])
        self.assertIsNone(s.state.snapshot()['frame'])

    def test_first_banner_once(self):
        from hud_reader import DrakeTracker
        tracker = DrakeTracker()
        for t in (350,350,351):
            tracker.sample({},t,banner=(1,None),first='Chemtech')
        self.assertEqual(tracker.stacks(351),[[],['Chemtech']])
        for t in (700,701):
            tracker.sample({},t,banner=(0,'Air'),first='Chemtech')
        self.assertEqual(tracker.stacks(701),[['Air'],['Chemtech']])

    def test_respawn_then_short_banner(self):
        from hud_reader import DrakeTracker
        t=DrakeTracker()
        t.sample({},350,first='Fire')
        t.sample(dict(dragon=299,kind='Water'),351,first='Fire')
        self.assertTrue(t.first_done)
        self.assertEqual(t.stacks(351),[[],[]])
        t.sample({},352,banner=(0,None))
        t.sample({},353,banner=(0,None))
        self.assertEqual(t.stacks(353),[['Fire'],[]])
        for at in (700,701):
            t.sample({},at,first='Fire',banner=(1,'Water'))
        self.assertEqual(t.stacks(701),[['Fire'],['Water']])

    def test_overlay_first_to_next(self):
        import json,time
        from urllib.request import urlopen
        from scoreboard import BroadcastServer
        s=BroadcastServer(port=0,reader=lambda:None)
        s.web.start()
        self.addCleanup(s.close)
        s.http.first_drake=(0,'Fire')
        def read(clock,values,left=None):
            s.state.accept(dict(clock=clock,blue_kills=0,red_kills=0),0,
                           dict(timers={'용':left},dragons=[[],[]]))
            s.http.vision=(time.monotonic(),clock,values,0)
            with urlopen(s.address+'/overlay',timeout=2) as response:
                return json.load(response)['hud']
        self.assertEqual(read(350,{})['vision']['kind'],'Fire')
        self.assertEqual(read(351,dict(dragon=299,kind='Water'),299)['vision']['kind'],'Water')
        self.assertEqual(read(352,{})['vision']['kind'],'Water')
        s.http.first_credit=(0,353,1,'Fire')
        self.assertEqual(read(353,{})['dragons'],[[],['Fire']])
        self.assertEqual(read(353,{})['vision']['kind'],'Water')
        self.assertEqual(read(354,dict(seenDragons=[[],['Fire']]))['dragons'],[[],['Fire']])
