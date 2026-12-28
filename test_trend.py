from unittest import TestCase
from spectator import extract

class Trend(TestCase):
    def test_window(self):
        events=[dict(EventTime=0,EventName='GameStart')]
        for t in (120,121,301):
            events.append(dict(EventTime=t,EventName='ChampionKill',KillerTeam=100))
        events.append(dict(EventTime=250,EventName='DragonKill',KillerTeam=200))
        h=extract(dict(gameData=dict(gameTime=300),allPlayers=[],events=events))
        self.assertEqual(h['trend']['counts'],[[1,0,0,0],[0,0,1,0]])
