import unittest
from scoreboard import parse


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(gameData=dict(gameTime=559.88), allPlayers=[
            dict(team=team, scores=dict(kills=k))
            for team in ('ORDER','CHAOS') for k in (0,0,0,0,1)])
        self.data['allPlayers'][0]['scores']['kills'] = 1

    def test_score(self):
        self.assertEqual(parse(self.data), dict(clock=559,blue_kills=2,red_kills=1))

    def test_missing(self):
        self.data['allPlayers'].pop()
        with self.assertRaises(ValueError):
            parse(self.data)

    def test_invalid(self):
        for value in [-1, None, True, '1']:
            self.data['allPlayers'][0]['scores']['kills'] = value
            with self.assertRaises(ValueError):
                parse(self.data)
