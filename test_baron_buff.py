from unittest import TestCase
from spectator import ObjectiveLog,extract
from score_editor import Edits

class Baron(TestCase):
    def test_seek_and_return(self):
        log=ObjectiveLog()
        data=dict(allPlayers=[dict(team='CHAOS',summonerName='A')])
        def sample(at,events=()):
            data['gameData']=dict(gameTime=at)
            data['events']=dict(Events=log.combine(data,events))
            return extract(data)
        event=dict(EventTime=1290.2,EventName='BaronKill',Assisters=['A'])
        self.assertEqual(sample(1291,[event])['baronBuff'],dict(side=1,at=1290.2))
        self.assertNotIn('baronBuff',sample(1280))
        self.assertEqual(sample(1469)['baronBuff']['side'],1)
        self.assertNotIn('baronBuff',sample(1471))
        self.assertNotIn('baronBuff',sample(1701,[dict(event,EventTime=1700,Assisters=[])]))

    def test_manual(self):
        e=Edits()
        score=dict(clock=1450,labels=['a','b','c'])
        e.apply(0,1400,dict(baronType='블루',baron='3:00',elderType='레드',elder='2:30'))
        h=e.project(0,score,{})[1]
        self.assertEqual(h['baronBuff'],dict(side=0,at=1400))
        self.assertEqual(h['elderBuff'],dict(side=1,at=1400))
        self.assertNotIn('baronBuff',e.project(0,dict(score,clock=1580),{})[1])
        with self.assertRaises(ValueError):
            e.apply(0,1400,dict(baronType='블루',baron='3:01'))
