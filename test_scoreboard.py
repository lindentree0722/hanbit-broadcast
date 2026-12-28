import unittest
from scoreboard import parse, read_game, ObjectiveLog, BroadcastServer
from unittest.mock import patch
from urllib.request import urlopen
import json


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
            parse(self.data,require_full=True)

    def test_invalid(self):
        for value in [-1, None, True, '1']:
            self.data['allPlayers'][0]['scores']['kills'] = value
            with self.assertRaises(ValueError):
                parse(self.data)

    def test_practice_overlay(self):
        self.data['allPlayers'] = self.data['allPlayers'][::5]
        server = BroadcastServer(port=0, reader=lambda:None)
        self.addCleanup(server.close)
        server.web.start()
        for count in (2, 1):
            self.data['allPlayers'] = self.data['allPlayers'][:count]
            with patch('scoreboard._read_api', side_effect=[self.data, {}]):
                frame = read_game(ObjectiveLog())
            hud = frame.pop('hud')
            server.state.accept(frame,0,hud)
            with urlopen(server.address+'/overlay',timeout=2) as response:
                packet = json.load(response)
            self.assertEqual(packet['score']['clock'],559)
            self.assertEqual(packet['score']['blue_kills'],1)
            self.assertIsNotNone(packet['hud'])

    def test_full_match_cannot_drop_to_practice(self):
        log = ObjectiveLog()
        with patch('scoreboard._read_api', side_effect=[self.data, {}, self.data]):
            read_game(log)
            self.data['allPlayers'] = self.data['allPlayers'][::5]
            with self.assertRaises(ValueError):
                read_game(log)
        self.data['allPlayers'] = []
        with self.assertRaises(ValueError):
            parse(self.data)
