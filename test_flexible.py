from unittest import TestCase
from unittest.mock import patch
from scoreboard import ObjectiveLog, read_game, parse
from legendary import Purchases


def game(a,b):
    players=[dict(team=t,championName=f'C{i}',items=[],
                  scores=dict(kills=1,deaths=0,assists=2,creepScore=8))
             for t,n in [('ORDER',a),('CHAOS',b)] for i in range(n)]
    return dict(gameData=dict(gameTime=800),allPlayers=players,events=dict(Events=[]))


class Flexible(TestCase):
    def test_formats(self):
        for a in range(6):
            for b in range(6):
                if not a+b:
                    continue
                with self.subTest(blue=a,red=b):
                    data=game(a,b)
                    players=data['allPlayers']
                    purchases=Purchases()
                    purchases.sample(players,798)
                    for p in players:
                        p['items']=[dict(itemID=3078)]
                    players[0]['items'].append(dict(itemID=3513))
                    purchases.sample(players,799)
                    expected=list(range(a))+list(range(5,5+b))
                    self.assertEqual(sorted(x['slot'] for x in purchases.sample(players,800)),expected)
                    with patch('scoreboard._read_api',side_effect=[data,{}]):
                        f=read_game(ObjectiveLog())
                    self.assertEqual((f['blue_kills'],f['red_kills']),(a,b))
                    self.assertEqual(list(map(len,f['hud']['lineup'])),[a,b])
                    self.assertEqual(f['hud']['herald']['slot'],expected[0])

    def test_limits(self):
        for a,b in [(0,0),(6,0),(2,6)]:
            with self.assertRaises(ValueError):
                parse(game(a,b))

    def test_drop(self):
        log=ObjectiveLog()
        with patch('scoreboard._read_api',side_effect=[game(3,3),{},game(3,2)]):
            read_game(log)
            with self.assertRaises(ValueError):
                read_game(log)
