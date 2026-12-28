from unittest import TestCase
from notices import recent


class Notices(TestCase):
    def test_streak(self):
        lookup={'alias':dict(team='CHAOS',championName='아리')}
        event=dict(EventTime=4,EventName='Multikill',KillStreak=3,KillerName='alias')
        rows=recent([event,event],5,lookup,False)
        self.assertEqual(rows,[])
        for count in range(2,6):
            self.assertFalse(recent([dict(event,KillStreak=count)],5,lookup,False))
        self.assertEqual(recent([dict(event,EventName='FirstBlood')],5,lookup,False)[0]['text'],'첫 킬')
        self.assertNotIn('alias',str(rows))
        self.assertFalse(recent([event],9,lookup,False))

    def test_soul(self):
        rows=[dict(EventTime=t,EventName='DragonKill',KillerTeam=100,DragonType='Air')
              for t in (300,650,970,1300)]
        self.assertFalse(recent(rows,1301,{},False))
        self.assertEqual(recent(rows,1301,{},True)[0]['text'],'드래곤 영혼')
