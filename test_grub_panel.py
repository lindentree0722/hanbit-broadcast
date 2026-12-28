"""Counter operations use the same edit projection as the OBS scoreboard."""
from unittest import TestCase
from unittest.mock import patch
from urllib.request import urlopen
import json
from scoreboard import BroadcastServer
from grub_panel import change


class GrubPanelTest(TestCase):
    def setUp(self):
        self.s = BroadcastServer(port=0,reader=lambda:None)
        self.addCleanup(self.s.close)
        self.s.web.start()
        self.gen=self.s.state.generation()
        self.s.state.accept(dict(clock=500,blue_kills=2,red_kills=1),
                            self.gen,dict(grubs=[1,None]))
        self.edits=self.s.http.edits

    def hud(self):
        with urlopen(self.s.address+'/overlay',timeout=2) as r:
            return json.load(r)['hud']

    def test_increment_from_current_and_release(self):
        self.assertEqual(change(self.s,0,1),(2,True))
        self.assertEqual(self.hud()['grubs'],[2,None])
        self.assertEqual(change(self.s,1,1),(1,True))
        self.assertEqual(self.hud()['grubs'],[2,1])
        self.assertEqual(change(self.s,0,-1),(1,True))
        self.assertEqual(change(self.s,0,None),(1,False))
        self.assertEqual(self.edits.read(self.gen),dict(grubs1='1'))
        self.assertEqual(change(self.s,1,-1),(0,True))
        self.assertEqual(self.hud()['grubs'],[1,0])
        self.assertEqual(change(self.s,1,None),(None,False))
        self.assertEqual(self.hud()['grubs'],[1,None])

    def test_preserves_unrelated_edits_and_clock(self):
        self.edits.apply(self.gen,490,dict(kills0='8',dragon='100',dragonType='바람'))
        change(self.s,1,1)
        self.assertEqual(self.edits.read(self.gen),
                         dict(kills0='8',dragon='100',dragonType='바람',grubs1='1'))
        self.assertEqual(self.hud()['vision']['dragon'],90)
        self.assertEqual(self.s.state.snapshot(include_hud=True)['hud']['grubs'],[1,None])

    def test_limits_and_reset(self):
        for _ in range(10):
            change(self.s,0,1)
        self.assertEqual(self.hud()['grubs'][0],6)
        for _ in range(10):
            change(self.s,0,-1)
        self.assertEqual(self.hud()['grubs'][0],0)
        self.s.reset_match(False)
        self.assertEqual(self.edits.read(self.s.state.generation()),{})
        with self.assertRaises(ValueError):
            change(self.s,0,1)

    def test_during_replay_and_hidden(self):
        with patch.object(self.s.timeline,'snapshot',return_value={'replay':True,'cue':None}):
            with self.assertRaises(ValueError):
                change(self.s,0,1)
        self.s.state.hide()
        with self.assertRaises(ValueError):
            change(self.s,1,1)
        self.assertEqual(self.edits.read(self.gen),{})
