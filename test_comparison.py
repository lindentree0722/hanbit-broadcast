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


class GoldTest(TestCase):
    def test_estimates(self):
        from comparison import estimate_gold, gold_accuracy
        row=dict(role='TOP',cs=10,kda='1/0/0',items=[3078])
        teams=[[row],[dict(row,cs=9,items=[])]]
        a=estimate_gold(teams,[0,0],300,'16.24')
        self.assertEqual(a[0]-a[1],20)
        self.assertIsNone(estimate_gold(teams,[0,0],300,'17.1'))
        self.assertIsNone(estimate_gold(teams,[None,0],300,'16.24'))
        self.assertEqual(gold_accuracy([(a,[a[0]+10,a[1]])]),dict(samples=1,mae=5,leader=1))
        self.assertIsNone(gold_accuracy([])['mae'])

    def test_estimate_gate(self):
        import os
        from unittest.mock import patch
        from spectator import extract
        players=[dict(team=t,championName='아리',position='TOP',items=[],
                      scores=dict(kills=0,deaths=0,assists=0,creepScore=1))
                 for t in ('ORDER','CHAOS')]
        data=dict(gameData=dict(gameTime=160,mapNumber=11),allPlayers=players,
                  events={'Events':[dict(EventName='GameStart',EventTime=0)]})
        with patch.dict(os.environ,HANBIT_ESTIMATE_PATCH='16.24'):
            self.assertIn('estimatedGold',extract(data))
            self.assertNotIn('estimatedGold',extract(data,partial=True))
            data['gameData']['gameVersion']='17.1.2'
            self.assertNotIn('estimatedGold',extract(data))
