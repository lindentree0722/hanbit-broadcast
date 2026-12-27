import json
import unittest
from urllib.request import urlopen
from unittest.mock import patch
from scoreboard import BroadcastServer, read_game
from spectator import extract


class SpectatorTest(unittest.TestCase):
    def setUp(self):
        self.events = [dict(EventName='GameStart', EventTime=0)]
        self.data = dict(gameData=dict(gameTime=60), events=dict(Events=self.events),
                         allPlayers=[dict(team='ORDER' if i<5 else 'CHAOS',
                             summonerName='private'+str(i), championName='champ'+str(i),
                             rawChampionName='game_character_displayname_Ahri',
                             items=[dict(itemID=1001,slot=0)]) for i in range(10)])

    def add(self, kind, at, **kw):
        self.events.append(dict(EventName=kind,EventTime=at,KillerName='private0',**kw))

    def test_feed_timers_and_privacy(self):
        self.assertEqual(extract(self.data)['timers'],{'용':240,'바론':1140})
        self.data['gameData']['gameTime']=1301
        self.add('DragonKill',1298,DragonType='Air')
        self.add('BaronKill',1299)
        self.add('ChampionKill',1300,VictimName='private6')
        self.events.append(self.events[-1])
        hud=extract(self.data)
        self.assertEqual(hud['timers'],{'용':297,'바론':358})
        self.assertEqual([x['kind'] for x in hud['feed']],['처치','바론','용'])
        self.assertEqual(hud['feed'][0]['victim'],'champ6')
        self.assertNotIn('private',json.dumps(hud))
        self.assertEqual(hud['feed'][0]['left'],'Ahri')
        self.assertEqual(hud['gold'],[None,None])
        self.data['gameData']['gameTime']=1305
        self.assertFalse(extract(self.data)['feed'])

    def test_soul_and_rewind(self):
        for at in [350,700,1050,1400]:
            self.add('DragonKill',at,DragonType='Fire')
        self.data['gameData']['gameTime']=1401
        self.assertEqual(extract(self.data)['timers'],{'장로':359,'바론':None})
        self.data['gameData']['gameTime']=710
        self.assertEqual(extract(self.data)['timers']['용'],290)

    def test_event_endpoint_fallback(self):
        for row in self.data['allPlayers']:
            row['scores'] = dict(kills=0)
        del self.data['events']
        self.add('TurretKilled', 45, TurretKilled='Turret_T2_C_01_A')
        with patch('scoreboard._read_api', side_effect=[self.data, {'Events':self.events}]):
            self.assertEqual(read_game()['hud']['towers'], [1,0])
        self.data.pop('events',None)
        with patch('scoreboard._read_api', side_effect=[self.data, OSError()]):
            self.assertIsNone(read_game()['hud']['towers'])

    def test_incomplete_history_and_aliases(self):
        self.events.clear()
        self.add('TurretKilled', 30, TurretKilled='Turret_T1_R_01_A')
        self.assertIsNone(extract(self.data)['towers'])
        self.events[0]['EventID'] = 0
        self.events.append(dict(EventName='DragonKill', EventTime=50, EventID=1,
                                DragonType='Water', KillerName='PRIVATE7'))
        self.assertEqual(extract(self.data)['dragons'], [[], ['Water']])
        self.assertEqual(extract(self.data)['towers'],[0,1])
        self.events[1]['EventID'] = 3
        self.assertIsNone(extract(self.data)['dragons'])

    def test_unknown_side_preserves_other_fields(self):
        self.events.append(dict(EventTime=50, EventName='DragonKill', KillerName='unknown'))
        self.add('TurretKilled',55,TurretKilled='Turret_T2_L_02_A')
        hud = extract(self.data)
        self.assertIsNone(hud['dragons'])
        self.assertEqual(hud['towers'],[1,0])
        self.assertEqual(hud['timers'],{'용':290,'바론':1140})

    def test_empty_log_and_no_active_countdown(self):
        self.events.clear()
        self.assertEqual(extract(self.data)['timers'], {'용':240,'바론':1140})
        self.data['gameData']['gameTime']=1521
        self.events.append(dict(EventName='GameStart',EventTime=0))
        self.add('TurretKilled', 50)
        self.assertEqual(extract(self.data)['timers'], {'용':None,'바론':None})

    def test_missing_objectives_despite_game_start(self):
        self.data['gameData']['gameTime']=1521
        for row in self.data['allPlayers']:
            row['scores']=dict(kills=0)
        self.add('TurretKilled',50)
        kills=[dict(EventName='BaronKill',EventTime=1500),
               dict(EventName='DragonKill',EventTime=1490,DragonType='Elder')]
        for extra in (kills,self.events+kills):
            with patch('scoreboard._read_api',side_effect=[self.data,{'Events':extra}]):
                self.assertEqual(read_game()['hud']['timers'],{'장로':329,'바론':339})

    def test_no_player_panel(self):
        hud = extract(self.data)
        self.assertNotIn('players', hud)
        self.assertNotIn('cds', hud)

    def test_overlay(self):
        server=BroadcastServer(port=0,reader=lambda:None)
        self.addCleanup(server.close)
        server.web.start()
        server.state.accept(dict(clock=60,blue_kills=1,red_kills=2),0,extract(self.data))
        def read():
            with urlopen(server.address+'/overlay',timeout=2) as r:
                return json.load(r)['hud']
        self.assertEqual(read()['timers']['용'],240)
        with urlopen(server.address+'/anseong.webp',timeout=2) as r:
            self.assertEqual(r.read(4),b'RIFF')
        server.timeline.sample(60)
        server.timeline.sample(45)
        self.assertIsNone(read())
        server.state.reset_samples()
        self.data["gameData"]["gameTime"]=45
        server.state.accept(dict(clock=45,blue_kills=0,red_kills=0),1,extract(self.data))
        self.assertEqual(read()['towers'],[0,0])
        self.assertEqual(read()['timers'],{'용':255,'바론':1155})
        self.data['gameData']['gameTime']=60
        server.timeline.sample(60)
        self.assertFalse(server.timeline.snapshot()['replay'])
        self.assertIsNone(read())  # still on the old scoreboard frame
        server.state.reset_samples()
        server.state.accept(dict(clock=60,blue_kills=1,red_kills=2),2,extract(self.data))
        self.assertEqual(read()['timers']['용'],240)
        server.state.hide()
        self.assertIsNone(read())
