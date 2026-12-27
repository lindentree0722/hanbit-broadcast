import unittest
from unittest.mock import patch
from scoreboard import read_game, vision_hud


class LiveClientTest(unittest.TestCase):
    def test_late_join(self):
        players = [dict(team=team, scores=dict(kills=k), summonerName=str(i))
                   for team, scores in [('ORDER', [7,4,6,11,1]), ('CHAOS', [3,4,3,7,7])]
                   for i,k in enumerate(scores)]
        events = [dict(EventName='GameStart', EventTime=1380, EventID=0),
                  dict(EventName='BaronKill', EventTime=1586.72, EventID=1,
                       KillerTeam='CHAOS', Stolen='True')]
        data = dict(gameData=dict(gameTime=1589), allPlayers=players,
                    events=dict(Events=events), activePlayer=dict(error='spectator'))
        with patch('scoreboard._read_api', side_effect=[data, data['events']]):
            frame = read_game()
        self.assertEqual((frame['blue_kills'], frame['red_kills']), (29,24))
        hud = frame['hud']
        self.assertIsNone(hud['towers'])
        self.assertEqual(len(hud['feed']), 1)
        self.assertTrue(hud['feed'][0]['stolen'])
        self.assertEqual(hud['feed'][0]['side'], 1)
        self.assertEqual(hud['timers']['바론'], 358)

    def test_restart_even_without_kills(self):
        from spectator import complete_history
        self.assertFalse(complete_history([dict(EventID=0, EventTime=1380, EventName='GameStart')]))

    def test_timer_priority(self):
        vision = dict(baron=9, dragon=10, centered=True, pit='herald')
        hud = dict(timers={'바론':353, '용':90})
        result = vision_hud(hud, vision, {}, 1594)
        self.assertEqual(result['vision'], {'pit':'baron'})
        self.assertEqual(vision_hud({}, vision, {}, 600)['vision'], vision)
        self.assertEqual(vision_hud(hud, vision, {}, 900)['vision']['pit'], 'herald')
