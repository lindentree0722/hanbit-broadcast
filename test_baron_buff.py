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

    def test_recovery(self):
        from objective_clock import LiveObjectives
        c=LiveObjectives()
        h=c.project(0,1300,dict(vision=dict(pit='baron',baron=345)))
        self.assertEqual(h['baronAt'],1285)
        self.assertTrue(h['baronEstimated'])
        self.assertNotIn('baronBuff',h)
        c.project(0,1301,dict(baronBuff=dict(side=1,at=1285)))
        self.assertEqual(c.project(0,1302,{})['baronBuff']['side'],1)
        self.assertNotIn('baronAt',c.project(0,1465,{}))

    def test_team_code(self):
        event=dict(EventTime=1290,EventName='BaronKill')
        data=dict(gameData=dict(gameTime=1300),events=dict(Events=[event]),allPlayers=[])
        self.assertEqual(extract(data)['baronAt'],1290)
        event['KillerTeam']='200'
        self.assertEqual(extract(data)['baronBuff']['side'],1)

    def test_banner_before_countdown(self):
        from hud_reader import BaronTracker
        from scoreboard import vision_hud
        tracker=BaronTracker()
        for t in (1300,1301):
            self.assertIsNone(tracker.sample({},t,False,0))
        event=tracker.sample(dict(pit='baron',baron=358),1302,False,None)
        self.assertEqual((event['side'],event['at']),(0,1300))
        api=dict(feed=[dict(kind='바론',side=1)],baronBuff=dict(side=1,at=1300))
        h=vision_hud(api,dict(baronEvent=event,baronBuff=dict(side=0,at=1300)),
                     dict(replay=False,cue=False),1302)
        self.assertEqual(len(h['feed']),1)
        self.assertEqual(h['baronBuff']['side'],1)
        self.assertIsNone(tracker.sample({},1303,True,1))

    def test_no_team_from_timer(self):
        from hud_reader import BaronTracker
        t=BaronTracker()
        self.assertIsNone(t.sample(dict(pit='herald',baron=359),1301,False,1))
        self.assertIsNone(t.sample(dict(pit='baron',baron=358),1302,False,None)['side'])
