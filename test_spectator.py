import json
import unittest
from urllib.request import urlopen
from scoreboard import BroadcastServer
from spectator import extract, Cooldowns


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
        self.assertEqual(hud['players'][0]['icon'],'Ahri')
        self.assertEqual(hud['gold'],[None,None])
        self.data['gameData']['gameTime']=1305
        self.assertFalse(extract(self.data)['feed'])

    def test_soul_and_rewind(self):
        for at in [350,700,1050,1400]:
            self.add('DragonKill',at,DragonType='Fire')
        self.data['gameData']['gameTime']=1401
        self.assertEqual(extract(self.data)['timers'],{'장로':359})
        self.data['gameData']['gameTime']=710
        self.assertEqual(extract(self.data)['timers']['용'],290)

    def test_cooldowns(self):
        c=Cooldowns()
        c.enter(0,100,3,'R',30)
        self.assertEqual(c.read(0,111),{'3R':19})
        self.assertEqual(c.read(0,130),{})
        self.assertEqual(c.read(1,111),{})

    def test_overlay(self):
        server=BroadcastServer(port=0,reader=lambda:None)
        self.addCleanup(server.close)
        server.web.start()
        server.state.accept(dict(clock=60,blue_kills=1,red_kills=2),0,extract(self.data))
        def read():
            with urlopen(server.address+'/overlay',timeout=2) as r:
                return json.load(r)['hud']
        self.assertEqual(len(read()['players']),10)
        with urlopen(server.address+'/anseong.webp',timeout=2) as r:
            self.assertEqual(r.read(4),b'RIFF')
        server.timeline.sample(60)
        server.timeline.sample(45)
        self.assertIsNone(read())
        server.state.hide()
        self.assertIsNone(read())
