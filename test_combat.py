from unittest import TestCase
from comparison import Comparison
from combat import nearby, FightTracker


class CombatTest(TestCase):
    def test_proximity(self):
        class Field:
            def resize(self,*args,**kwargs):
                return self
            def load(self):
                return self
            def __getitem__(self,point):
                x,y=point
                if 80<=x<=self.end and y==44:
                    return (38,134,241)
                if self.red<=x<=self.red+25 and y==64:
                    return (235,45,44)
                return (24,35,22)
        field=Field()
        field.end=107
        field.red=260
        self.assertFalse(nearby(field))
        field.red=130
        self.assertTrue(nearby(field))
        tracker=FightTracker()
        self.assertFalse(tracker.update(field,0))
        self.assertFalse(tracker.update(field,.3))
        field.end=106
        self.assertFalse(tracker.update(field,.6))
        field.end=100
        self.assertTrue(tracker.update(field,.9))
        field.end=107
        self.assertFalse(tracker.update(field,1.2))
        field.red=260
        field.end=98
        self.assertFalse(tracker.update(field,1.5))
        field.red=130
        field.end=91
        self.assertFalse(tracker.update(field,4))

    def test_auto(self):
        c=Comparison(lambda:now)
        c.automatic(True)
        s=dict(output=dict(clock=0,blue_kills=0),generation=1,mode='auto',labels=['A','B','C'])
        hud=dict(lineup=[[{}],[{}]])
        def visible(danger=False, replay=False):
            s['output']['clock']=now
            if danger is not None:
                c.observe(1,danger)
            return 'comparison' in c.project(s,hud,dict(replay=replay))
        for now in range(5):
            self.assertFalse(visible())
        now=5
        self.assertTrue(visible())
        self.assertFalse(visible(True))
        for now in range(11,20):
            self.assertEqual(visible(),now>=16)
        s['output']['blue_kills']=1
        self.assertFalse(visible())
        for now in range(20,28):
            visible()
        self.assertTrue(c.kda_active())
        now=29
        self.assertFalse(visible(None))
        self.assertFalse(visible(replay=True))
        self.assertTrue(c.auto)
        c.hide()
        self.assertFalse(c.auto)
