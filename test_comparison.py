from unittest import TestCase
from comparison import Comparison


class CompareTest(TestCase):
    def test_expiry(self):
        now=0
        c=Comparison(lambda:now)
        snap=dict(mode='auto',output=dict(clock=44),labels=['a','b','c'],generation=0)
        c.update(snap,[1500,1200],True)
        hud=dict(lineup=[[],[]])
        self.assertIn('comparison',c.project(snap,hud,{}))
        now=10
        self.assertNotIn('comparison',c.project(snap,hud,{}))
        c.update(snap,show=True)
        self.assertFalse(c.project(snap,hud,dict(replay=True)))
        now=13
        self.assertNotIn('comparison',c.project(snap,hud,{}))
        with self.assertRaises(ValueError):
            c.update(snap,[15,30])
        snap['generation']=1
        self.assertFalse(c.project(snap,hud,{}))

    def test_manual_only(self):
        from unittest.mock import Mock
        now=120
        c=Comparison(lambda:now)
        hud=dict(lineup=[[{}]*5,[{}]*5])
        snap=dict(mode='auto',output=dict(clock=120),hud=hud,labels=['a','b','c'],generation=0)
        server=Mock()
        server.state.snapshot.return_value=snap
        server.timeline.snapshot.return_value={}
        def visible():
            return 'comparison' in c.project(snap,hud,{})
        for now in (120,240,360):
            self.assertFalse(visible())
        c.update(snap,[12345,12346])
        self.assertFalse(visible())
        c.toggle_kda(server)
        self.assertEqual(c.project(snap,hud,{})['comparison']['points'],[])
        now+=9.9
        self.assertTrue(visible())
        now=960
        self.assertTrue(visible())
        self.assertTrue(c.kda_active())
        c.toggle_kda(server)
        self.assertFalse(c.kda_active())
        self.assertFalse(visible())
        c.toggle_kda(server)
        c.hide()
        self.assertFalse(visible())
        c.toggle_kda(server)
        c.project(snap,hud,dict(replay=True))
        self.assertFalse(visible())
        server.timeline.snapshot.return_value=dict(replay=True)
        with self.assertRaises(ValueError):
            c.toggle_kda(server)
        server.timeline.snapshot.return_value={}
        snap['hud']=None
        with self.assertRaises(ValueError):
            c.toggle_kda(server)
        self.assertFalse(visible())
