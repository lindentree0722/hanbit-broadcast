import json
from unittest import TestCase
from unittest.mock import patch
from spectator import extract
from herald_probe import sample


class HeraldTest(TestCase):
    def setUp(self):
        self.players = [dict(team='ORDER' if i<5 else 'CHAOS', items=[],
                             championName='C'+str(i), rawChampionName='key_C'+str(i),
                             riotIdGameName='private'+str(i)) for i in range(10)]
        self.events = dict(Events=[dict(EventName='HeraldKill', EventTime=900,
                                        KillerName='private0')])
        self.game = dict(allPlayers=self.players, events=self.events,
                         gameData=dict(gameTime=902))
        self.eye = dict(itemID=3513,slot=6)

    def test_distinct_holder_and_killer(self):
        self.assertEqual(extract(self.game)['herald'],dict(side=0))
        self.players[2]['items']=[self.eye]
        self.assertEqual(extract(self.game)['herald'],dict(side=0,slot=2,champion='C2',icon='C2'))
        self.game['gameData']['gameTime']=906
        self.players[2]['items']=[]
        self.assertNotIn('herald',extract(self.game))
        self.game['gameData']['gameTime']=898
        self.assertNotIn('herald',extract(self.game))

    def test_missing_event_and_conflicts(self):
        self.events['Events']=[]
        self.players[7]['items']=[self.eye]
        self.assertEqual(extract(self.game)['herald']['side'],1)
        self.players[1]['items']=[self.eye]
        self.assertNotIn('herald',extract(self.game))
        self.players[1]['items']=None
        self.assertNotIn('herald',extract(self.game))

    def test_probe(self):
        self.players[2]['items']=[self.eye]
        with patch('herald_probe.fetch',side_effect=[self.game,self.events]),patch(
                'herald_probe.get',return_value=self.players):
            clock,report=sample()
        self.assertEqual(clock,902)
        self.assertEqual(report['inventory'],report['playerlist'])
        self.assertEqual(report['eventKills'],1)
        self.assertNotIn('private',json.dumps(report))
