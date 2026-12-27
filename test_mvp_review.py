from unittest import TestCase
from mvp_review import shortlist,ROLES
from broadcast_state import BroadcastState


class Review(TestCase):
    def test_clear(self):
        s=BroadcastState()
        labels,_=s.mvp_context()
        s.publish_result(labels,0,dict(clock=100,blue_kills=3,red_kills=2))
        _,r=s.mvp_context()
        self.assertTrue(s.choose_mvp(r,dict(name='A')))
        self.assertEqual(s.mvp_card(None)['name'],'A')
        s.clear_result()
        self.assertIsNone(s.mvp_card(None))
        self.assertFalse(s.choose_mvp(r,dict(name='A')))

    def test_shortlist(self):
        self.assertFalse(shortlist(None))
        team=[dict(role=r,name=r,damage=1,cs=1,vision=1,assists=1,gold=1,
                   deaths=2,participation=.2,objectives=1) for r in ROLES]
        second=[dict(p) for p in team]
        for p in second[:3]:
            p.update(gold=2,deaths=1,damage=2,participation=.5,objectives=2)
        self.assertEqual(len(shortlist([team,second])),3)
        second[1]['objectives']=None
        self.assertFalse(shortlist([team,second]))
