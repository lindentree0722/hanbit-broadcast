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
