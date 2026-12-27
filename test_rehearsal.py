from unittest import TestCase
from unittest.mock import patch
from urllib.request import urlopen
import json
from scoreboard import BroadcastServer
from rehearsal_check import check,game_check


class Rehearsal(TestCase):
    def test_scenes(self):
        server=BroadcastServer(port=0,reader=lambda:dict(clock=101,blue_kills=1,red_kills=0))
        server.start()
        try:
            def get(path):
                with urlopen(server.address+path,timeout=2) as resp:
                    return json.load(resp)
            server.countdown.change('start',10)
            state=server.state
            labels,_=state.result_input()
            state.publish_result(labels,0,dict(clock=101,blue_kills=1,red_kills=0))
            state.choose_mvp(state.mvp_context()[1],dict(name='A'))
            self.assertEqual(get('/waiting-state')['countdown']['status'],'running')
            self.assertEqual(get('/graphics-state')['mvp']['name'],'A')
            self.assertEqual(get('/scene-state')['result']['winner'],0)
            self.assertNotIn('mvp',get('/overlay'))
            state.clear_result()
            self.assertIsNone(get('/graphics-state')['mvp'])
        finally:
            server.close()

    def test_no_raw_diagnostics(self):
        with patch('rehearsal_check._read_api',side_effect=ValueError('private')):
            self.assertNotIn('private',str(check(game_check)))

    def test_bad_inventory_keeps_objective_hud(self):
        from spectator import extract
        players=[dict(team=team,championName='A',items=3,
                      scores=dict(kills=1,deaths=0,assists=0,creepScore=2))
                 for team in ('ORDER','CHAOS') for _ in range(5)]
        hud=extract(dict(gameData=dict(gameTime=10),allPlayers=players))
        self.assertEqual(hud['timers']['용'],290)
        self.assertNotIn('lineup',hud)

    def test_same_score_wrong_teams(self):
        from result_import import matches
        from broadcast_state import BroadcastState
        teams=[[dict(name=team+str(i),kills=1) for i in range(5)] for team in ('A','B')]
        observed=[[dict(champ=p['name']) for p in t] for t in teams]
        frame=dict(clock=100,blue_kills=5,red_kills=5)
        state=BroadcastState()
        state.accept(frame,0,dict(lineup=observed))
        self.assertTrue(matches(teams,frame,state.last_lineup()))
        self.assertFalse(matches(teams[::-1],frame,state.last_lineup()))
        state.resume_auto()
        self.assertIsNone(state.last_lineup())
