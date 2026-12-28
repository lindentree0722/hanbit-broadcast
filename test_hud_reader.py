import unittest
import json
import time
from urllib.request import urlopen
from scoreboard import BroadcastServer, vision_hud
from hud_reader import DrakeTracker
from hud_reader import classify, confirm, ICONS, KINDS, PitTracker, stable, digit, DIGITS, region


class HudTests(unittest.TestCase):
    def test_minimap_once_per_match(self):
        from types import SimpleNamespace
        from hud_reader import fit_minimap
        http = SimpleNamespace()
        def sample(gen, distance, readings=None):
            box = (208, 722-distance, 400, 838-distance)
            fit_minimap(http, gen, 2048, 1152, (1648,300), box, box,
                        readings if readings is not None else dict(dragon=250, grubs=420))
        sample(1, 286, dict(dragon=250))
        sample(1, 30)
        self.assertFalse(hasattr(http, 'minimap'))
        sample(1, 286)
        sample(1, 429)
        self.assertEqual(http.minimap[1], dict(width=283/2048,height=136/1152,bottom=286/1152))
        sample(2, 429)
        self.assertEqual(http.minimap[1]['width'], 424.5/2048)
        self.assertEqual(http.minimap[1]['bottom'], 429/1152)


    def test_pit_handoff_and_rewind(self):
        tracker = PitTracker()
        def sample(key, clock=60):
            return tracker.update(key,clock)
        sample('grubs')
        self.assertEqual(sample('grubs'),'grubs')
        self.assertEqual(sample('herald'),'grubs')
        self.assertEqual(sample(None),'grubs')
        self.assertEqual([sample('herald') for _ in range(3)][-1],'herald')
        self.assertEqual([sample('baron') for _ in range(3)][-1],'baron')
        self.assertIsNone(sample('grubs',30))
        self.assertEqual(sample('grubs',30),'grubs')

    def test_dragon_signatures(self):
        self.assertEqual(set(KINDS),set(ICONS))
        for key, feature in ICONS.items():
            self.assertEqual(classify(feature, ICONS), key)
        self.assertIsNone(classify((bytes(64),(0,0,0)), ICONS))
        ref = ICONS['Air']
        self.assertIsNone(classify(ref, {'Air':ref, 'Earth':ref}))

    def test_centered_dragon_without_timer(self):
        row = dict(kind='Fire',centered=True)
        self.assertEqual(confirm(row,row,'Fire'), row)
        self.assertEqual(confirm(row,row,'Earth'), {})
        self.assertEqual(confirm(row,dict(kind='Fire',dragon=111),'Fire'), {})
        self.assertEqual(confirm(row,{},'Fire'), {})

    def test_drake_transition(self):
        tracker = DrakeTracker()
        ready = dict(centered=True,kind='Fire')
        next_spawn = dict(dragon=299,kind='Water')
        self.assertIsNone(tracker.sample(next_spawn,450))
        tracker.sample(ready,800)
        event = tracker.sample(next_spawn,801)
        self.assertEqual(event['element'],'Fire')
        self.assertIsNone(event['side'])
        self.assertIsNone(tracker.sample({},802,True))
        tracker.sample(ready,800)
        self.assertIsNone(tracker.sample(next_spawn,801))
        tracker.sample(ready,902)
        self.assertIsNone(tracker.sample(next_spawn,925))
        tracker.sample(ready,930)
        self.assertIsNone(tracker.sample(dict(dragon=220),931))
        tracker.sample(dict(centered=True,kind='Elder'),2000)
        self.assertEqual(tracker.sample(dict(dragon=358),2001)['kind'],'장로')

    def test_priority(self):
        event = dict(at=600,kind='용',side=None)
        v = dict(drakeEvent=event)
        live = dict(replay=False,cue=None)
        api = dict(feed=[dict(at=599,kind='용',side=1)])
        self.assertEqual(vision_hud(api,v,live,601)['feed'],api['feed'])
        self.assertEqual(vision_hud({},v,live,601)['feed'],[event])
        for state in [dict(live,replay=True),dict(live,cue={'label':'LIVE'})]:
            self.assertEqual(vision_hud({},v,state,601),dict(vision={}))
        self.assertNotIn('feed',vision_hud({},v,live,605))

    def test_banner_without_timer_and_repeat(self):
        t = DrakeTracker()
        b = (0,'Air')
        self.assertIsNone(t.sample({},95,banner=b))
        self.assertEqual(t.sample({},95,banner=b)['side'],0)
        for _ in range(12):
            t.sample({},96,banner=b)
        self.assertEqual(t.stacks(96),[['Air'],[]])
        t.sample({},80,True)
        self.assertEqual(t.stacks(80),[[],[]])
        t.sample({},95,banner=b)
        self.assertIsNone(t.sample({},96,banner=b))
        self.assertEqual(len(t.history),1)

    def test_red_banner_upgrades_pending(self):
        t = DrakeTracker()
        t.sample(dict(centered=True,kind='Water'),410)
        t.sample(dict(dragon=299),411,banner=(1,None))
        e = t.sample({},411,banner=(1,None))
        self.assertEqual((e['side'],e['element']),(1,'Water'))
        values = dict(seenDragons=t.stacks(411),drakeEvent=e)
        api = dict(dragons=[[],['Water']],feed=[dict(kind='용',side=None)])
        h = vision_hud(api,values,dict(replay=False,cue=None),411)
        self.assertEqual(h['dragons'],[[],['Water']])
        self.assertEqual(h['feed'][0]['side'],1)
        self.assertEqual(len(h['feed']),1)

    def test_missing_capture_dependency_reported(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from hud_reader import start
        server = SimpleNamespace()
        with patch('hud_reader.watch',side_effect=ModuleNotFoundError('mss')), \
                patch('threading.Thread') as thread, patch('builtins.print') as log:
            start(server)
            thread.call_args.kwargs['target']()
            self.assertIn('StartVision.cmd', server.vision_status)
            self.assertIn('requirements-vision.txt',str(log.call_args))

    def test_timer_location(self):
        from hud_reader import locate_timer
        class Panel:
            size = (370,620)
            def load(self):
                return self
            def __getitem__(self, point):
                x,y=point
                if 257 <= x < 353 and 131 <= y < 218:
                    return ((6,67,113),(160,107,2),(120,2,16))[(y-131)//29]
                return (0,0,0)
        self.assertEqual(locate_timer(Panel()),(161,102,353,218))
        class Empty(Panel):
            def __getitem__(self, point):
                return (0,0,0)
        self.assertIsNone(locate_timer(Empty()))

    def test_digits(self):
        for n, variants in DIGITS.items():
            for v in variants:
                self.assertEqual(digit(v), n)
        self.assertIsNone(digit(0))

    def test_slot_filter(self):
        self.assertEqual(region(2048,1152), (1856,736,2048,852))
        a = dict(herald=89, grubs=111, dragon=107, kind='Air')
        b = dict(herald=88, dragon=106, kind='Air')
        self.assertEqual(stable(a,b),b)
        self.assertEqual(stable(a,dict(dragon=290,kind='Air')), {})
        self.assertEqual(stable(a,dict(dragon=106,kind='Fire')), dict(dragon=106))

    def test_series_swap_and_reset(self):
        s = BroadcastServer(port=0,reader=lambda:None)
        self.addCleanup(s.close)
        s.web.start()
        s.http.series = {'Alpha':1,'Beta':0}
        for teams, expected in [(['Beta','Alpha'],[0,1]),(['Alpha','Gamma'],[0,0])]:
            s.state.set_labels(teams+['Final'])
            s.reset_match(False)
            s.state.accept(dict(clock=60,blue_kills=0,red_kills=0),s.state.generation(),{})
            with urlopen(s.address+'/overlay',timeout=2) as r:
                self.assertEqual(json.load(r)['series'],expected)

    def test_server_expiry(self):
        s = BroadcastServer(port=0,reader=lambda:None)
        self.addCleanup(s.close)
        s.web.start()
        s.state.accept(dict(clock=60, blue_kills=1, red_kills=1),0,{})
        def read(age,clock):
            s.http.vision = (time.monotonic()-age,clock,{'herald':89},0)
            with urlopen(s.address+'/overlay',timeout=2) as r:
                return json.load(r)['hud'].get('vision')
        self.assertEqual(read(0,60),{'herald':89})
        self.assertIsNone(read(2,60))
        self.assertIsNone(read(0,45))
        s.state.resume_auto()
        s.state.accept(dict(clock=60,blue_kills=0,red_kills=0),1,{})
        self.assertIsNone(read(0,60))


class BackgroundTests(unittest.TestCase):
    def test_window_selection(self):
        from unittest.mock import Mock
        from hud_reader import game_window
        win = Mock()
        win.FindWindowW.return_value = 44
        win.IsWindowVisible.return_value = True
        win.IsIconic.return_value = False
        win.GetForegroundWindow.return_value = 44
        self.assertEqual(game_window(win),(44,False))
        win.GetForegroundWindow.return_value = 77
        self.assertEqual(game_window(win),(44,True))
        win.IsIconic.return_value = True
        self.assertEqual(game_window(win),(None,False))
        win.FindWindowW.return_value = None
        self.assertEqual(game_window(win),(None,False))

    def test_frame_expiry_and_cleanup(self):
        from unittest.mock import Mock, patch
        from hud_reader import WindowFeed
        ctrl = Mock()
        with patch('hud_reader.time.monotonic',return_value=20), WindowFeed() as f:
            f.target = (44,1920,1080)
            f.control = ctrl
            f.started = 19
            f.latest = (18,'stale','stale')
            self.assertIsNone(f.take(*f.target))
            f.latest = (19.9,'timer','banner')
            self.assertEqual(f.take(*f.target),('timer','banner'))
            self.assertIsNone(f.take(*f.target))
        ctrl.stop.assert_called_once()
