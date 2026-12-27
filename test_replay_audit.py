from unittest import TestCase
from replay_audit import summarize


class Audit(TestCase):
    def test_privacy_and_drift(self):
        players=[dict(team=t,items=[],scores=dict(kills=0),riotId='secret')
                 for t in ('ORDER','CHAOS') for _ in range(5)]
        players[3]['items']=[dict(itemID=3513)]
        event=dict(EventName='ChampionKill',EventTime=11,KillerName='private',VictimName='hidden')
        data=dict(gameData=dict(gameTime=13),allPlayers=players,
                  events=dict(Events=[event,dict(event,EventTime=11.6)]))
        row=summarize(data,None,players,30)
        self.assertTrue(row['rewind'])
        self.assertIsNone(row['extra'])
        self.assertEqual(row['all'][4],2)
        self.assertEqual(row['merged'][4],1)
        self.assertEqual(row['playerlist']['eye'],'ORDER')
        for name in ('secret','private','hidden'):
            self.assertNotIn(name,str(row))
