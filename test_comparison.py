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
        self.assertFalse(c.project(snap,hud,dict(replay=True)))
        now=13
        self.assertNotIn('comparison',c.project(snap,hud,{}))
        with self.assertRaises(ValueError):
            c.update(snap,[15,30])
        snap['generation']=1
        self.assertFalse(c.project(snap,hud,{}))
