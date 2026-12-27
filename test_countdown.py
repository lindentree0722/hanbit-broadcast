import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.request import urlopen
from countdown import CountdownManager, parse_time
from scoreboard import BroadcastServer


class Waiting(TestCase):
    def test_parser(self):
        self.assertEqual(parse_time('05:30'),330)
        dt=datetime(2026,12,28,16,31,40)
        self.assertEqual(parse_time('17:00', True, dt),dt.replace(hour=17,minute=0,second=0).timestamp())
        for bad in ('24:00','16:31','15:00','00:60',''):
            with self.assertRaises(ValueError):
                parse_time(bad, True, dt)

    def test_resume_and_restore(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'waiting.json'
            now=100
            c=CountdownManager(path,lambda:now)
            c.change('target',160)
            now=115
            c=CountdownManager(path,lambda:now)
            self.assertEqual(c.snapshot()['remaining_seconds'],45)
            c.change('pause')
            c.change('adjust',-10)
            c.change('toggle')
            now=200
            c=CountdownManager(path,lambda:now)
            self.assertFalse(c.snapshot()['visible'])
            self.assertEqual(c.snapshot()['remaining_seconds'],35)
            c.change('resume')
            c.change('adjust',60)
            self.assertEqual(c.snapshot()['target_at'],295)
            now=300
            self.assertEqual(c.snapshot()['status'],'finished')
            self.assertEqual(c.snapshot()['remaining_seconds'],0)
            c.change('delay')
            self.assertEqual(c.snapshot()['status'],'delayed')
            c.change('reset')
            self.assertEqual(c.snapshot()['status'],'idle')
            path.write_text('{')
            self.assertEqual(CountdownManager(path).snapshot()['version'],0)

    def test_scene_isolation(self):
        server=BroadcastServer(port=0,reader=lambda:dict(clock=0,blue_kills=0,red_kills=0))
        server.start()
        try:
            server.countdown.change('start',90)
            def get(route):
                with urlopen(server.address+route,timeout=3) as response:
                    return json.load(response)
            self.assertEqual(get('/waiting-state')['countdown']['status'],'running')
            for route in ('/graphics-state','/scene-state','/overlay'):
                self.assertNotIn('countdown',get(route))
        finally:
            server.close()
