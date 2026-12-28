import json
import unittest
from urllib.request import urlopen
from unittest.mock import patch
from scoreboard import BroadcastServer, read_game
from objective_probe import event_summary, overlay_summary, report
from spectator import ObjectiveLog, extract


class SpectatorTest(unittest.TestCase):
    def test_persistent_three(self):
        self.data['gameData']['gameTime']=2500
        self.events.extend(dict(EventName='DragonKill',DragonType='Air',
                                EventTime=t,KillerTeam='ORDER') for t in (320,660,990,1320))
        self.assertEqual([e['at'] for e in extract(self.data)['recentEvents']],[660,990,1320])

    def test_drake_spawn(self):
        self.data['gameData']['gameTime']=300
        self.assertEqual(extract(self.data)['drakeSpawnAt'],300)
        self.assertNotIn('drakeSpawnAt',extract(self.data,partial=True))
        self.events.append(dict(EventName='DragonKill',EventTime=300,DragonType='Fire'))
        self.assertNotIn('drakeSpawnAt',extract(self.data))

    def test_recent_champion_kills(self):
        self.add('ChampionKill',10,VictimName='private6')
        self.events.append(self.events[-1])
        self.add('Multikill',10,KillStreak=2)
        self.events.append(dict(EventName='ChampionKill',EventTime=20,
                                KillerName='private7',VictimName='private1'))
        hud=extract(self.data)
        self.assertFalse(hud['feed'])
        self.assertEqual([e['side'] for e in hud['recentEvents']],[0,1])
        self.assertEqual(hud['recentEvents'][0]['victim'],'champ6')
        self.assertNotIn('private',str(hud['recentEvents']))

    def test_handoff_after_live_feed(self):
        for at in (10,20,30,56):
            self.add('ChampionKill',at,VictimName='private6')
        hud=extract(self.data)
        self.assertEqual([e['at'] for e in hud['feed']],[56])
        self.assertEqual([e['at'] for e in hud['recentEvents']],[10,20,30])
        self.data['gameData']['gameTime']=61
        hud=extract(self.data)
        self.assertEqual(hud['feed'],[])
        self.assertEqual([e['at'] for e in hud['recentEvents']],[20,30,56])

    def test_turret_detail_and_credit(self):
        self.add('TurretKilled',40,TurretKilled='Turret_T2_C_04_A')
        hud=extract(self.data)
        self.assertEqual(hud['towers'],[1,0])
        self.assertEqual(hud['recentEvents'],[dict(at=40,side=1,turret=True,text='미드 2차 포탑 파괴')])
        self.add('TurretKilled',43,TurretKilled='unknown')
        self.events.append(dict(EventName='TurretKilled',EventTime=45,TurretKilled='Turret_TOrder_L9_P1'))
        self.events.append(dict(EventName='TurretKilled',EventTime=46))
        rows=extract(self.data)['recentEvents']
        self.assertEqual([r['side'] for r in rows],[1,0,None])
        self.assertTrue(all(r['text']=='포탑 파괴' for r in rows))

    def test_turret_formats(self):
        from spectator import turret_text
        for key,expected in [('T1_L_03_A','탑 1차'),('T2_R_01_A','바텀 3차'),
                             ('T1_C_02_A','넥서스'),('TOrder_L2_P3_123','미드 3차')]:
            self.assertEqual(turret_text('Turret_'+key,11),expected+' 포탑 파괴')
            self.assertEqual(turret_text('Turret_'+key,12),'포탑 파괴')
        self.assertEqual(turret_text('Turret_T1_R_05_A',11),'포탑 파괴')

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
        self.assertEqual(extract(self.data)['towers'], [0,1])
        self.assertIn('towers', extract(self.data)['partial'])
        self.events[0]['EventID'] = 0
        self.events.append(dict(EventName='DragonKill', EventTime=50, EventID=1,
                                DragonType='Water', KillerName='PRIVATE7'))
        self.assertEqual(extract(self.data)['dragons'], [[], ['Water']])
        self.assertEqual(extract(self.data)['towers'],[0,1])
        self.events[1]['EventID'] = 3
        self.assertIn('dragons', extract(self.data)['partial'])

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

    def poll(self, extra, log=None):
        for row in self.data['allPlayers']:
            row.setdefault('scores',dict(kills=0))
        with patch('scoreboard._read_api',side_effect=[self.data, {'Events':extra}]):
            return read_game(log)['hud']

    def test_split_logs_different_ids_same_kill_and_tower(self):
        self.data['gameData']['gameTime']=405
        self.add('TurretKilled',380,TurretKilled='Turret_T2_C_02_A',EventID=0)
        extra=[dict(self.events[-1],EventID=1),
               dict(EventName='DragonKill',EventTime=403,EventID=0,
                    KillerName='Private8#KR1',DragonType='Earth')]
        hud=self.poll(extra)
        self.assertEqual(hud['towers'],[1,0])
        self.assertEqual(hud['dragons'],[[],['Earth']])
        self.assertEqual(hud['timers']['용'],298)
        self.assertEqual([e['kind'] for e in hud['feed']], ['용'])
        self.assertEqual(hud['feed'][0]['side'],1)
        self.assertNotIn('private',json.dumps(hud).lower())

    def test_log_survives_missing_data_and_respects_rewind(self):
        self.data['gameData']['gameTime']=404
        log=ObjectiveLog()
        self.data['allPlayers'][0]['scores']=dict(kills=29)
        extra=[dict(EventName='DragonKill',EventTime=403,DragonType='Fire',KillerName='private0'),
               dict(EventName='TurretKilled',EventTime=395,TurretKilled='Turret_T1_R_02_A')]
        self.assertEqual(self.poll(extra, log)['feed'][0]['kind'],'용')
        self.assertNotIn('private',str(log.rows))
        self.data['gameData']['gameTime']=390
        self.assertIsNone(self.poll([], log)['dragons'])
        self.data['gameData']['gameTime']=420
        hud=self.poll([],log)
        self.assertEqual(hud['dragons'],[['Fire'],[]])
        self.assertEqual(hud['towers'],[0,1])
        self.assertIn('dragons',hud['partial'])
        self.assertFalse(hud['feed'])
        self.assertIsNone(self.poll([],ObjectiveLog())['towers'])

    def test_unknown_killer_and_teamfight_do_not_erase_dragon(self):
        self.events.append(dict(EventName='DragonKill',EventTime=56,DragonType='Earth'))
        for i in range(5):
            self.add('ChampionKill',57+i*.3,VictimName='private'+str(i))
        hud=self.poll([])
        self.assertIn('용',[e['kind'] for e in hud['feed']])
        self.assertIsNone(hud['dragons'])
        self.assertEqual(len(hud['feed']),4)

    def test_readonly_probe_does_not_export_player_names(self):
        self.add('DragonKill', 55, DragonType='Earth')
        spec = {'paths': {'/replay/game': {'get': {}}, '/replay/other': {'post': {}}}}
        with patch('objective_probe.overlay_summary',return_value=None), patch('objective_probe.get', side_effect=[spec, {'time':60}, {},
                   self.data, {'Events':self.events}]) as calls:
            result = report()
        self.assertEqual(result['replayGET'], ['/replay/game'])
        self.assertEqual(result['merged']['DragonKill'], 1)
        self.assertEqual(result['dragonsWithoutTeam'], 0)
        self.assertNotIn('private', json.dumps(result))
        self.assertEqual(calls.call_count,5)

    def test_probe_repeated_turrets_and_unknown_events(self):
        rows = [dict(EventName='TurretKilled', EventTime=30+i%6,
                     TurretKilled='Turret_T2_C_0%d_A' % (i%6), KillerName='private')
                for i in range(32)]
        rows.append(dict(EventName='OtherObjective', DragonType='Water', KillerName='private'))
        stats=event_summary({'Events':rows})
        self.assertEqual(stats['names']['TurretKilled'],32)
        self.assertEqual(stats['turrets']['T2'],[[5,1]]*4+[[6,1]]*2)
        self.assertEqual(stats['names']['OtherObjective'],1)
        self.assertEqual(stats['dragonTypeFields'],1)
        self.assertEqual(stats['invalidTimes'],1)
        self.assertNotIn('private',json.dumps(stats))

    def test_probe_actual_overlay_without_names(self):
        server=BroadcastServer(port=0,reader=lambda:None)
        self.addCleanup(server.close)
        server.web.start()
        self.add('TurretKilled',45,TurretKilled='Turret_T1_L_01_A')
        self.add('DragonKill',59,DragonType='Fire')
        server.state.accept(dict(clock=60,blue_kills=0,red_kills=0),0,extract(self.data))
        output=overlay_summary(server.http.server_port)
        self.assertEqual(output['towers'],[0,1])
        self.assertEqual(output['dragons'],[1,0])
        self.assertEqual(output['dragonAlerts'],1)
        self.assertNotIn('champ0',json.dumps(output))
        server.state.hide()
        self.assertFalse(overlay_summary(server.http.server_port)['hud'])

    def test_missing_team_does_not_erase_another_dragon(self):
        self.data['gameData']['gameTime']=730
        self.add('DragonKill', 360, DragonType='Air')
        self.events.append(dict(EventName='DragonKill', EventTime=729, DragonType='Water'))
        hud = self.poll([])
        self.assertEqual(hud['dragons'], [['Air'], []])
        self.assertEqual(hud['partial'], ['dragons'])
        self.assertEqual(hud['feed'][0]['kind'], '용')
        self.assertIsNone(hud['feed'][0]['side'])

    def test_records_added_by_second_api_when_both_timers_present(self):
        self.data['gameData']['gameTime']=365
        self.add('DragonKill',362,DragonType='Fire')
        tower = dict(EventName='TurretKilled', EventTime=360,
                     TurretKilled='Turret_T2_L_03_A')
        hud = self.poll([tower])
        self.assertEqual(hud['towers'],[1,0])
        self.assertEqual(hud['dragons'],[['Fire'],[]])

    def test_future_turret_record_cannot_mask_earlier_destruction(self):
        self.data['gameData']['gameTime'] = 1918
        log = ObjectiveLog()
        self.add('TurretKilled', 2026, TurretKilled='Turret_T2_C_02_A')
        prior = dict(EventName='TurretKilled', EventTime=1800, TurretKilled='Turret_T2_C_02_A')
        self.assertEqual(self.poll([prior], log)['towers'], [1, 0])
        self.data['gameData']['gameTime'] = 2030
        self.poll([], log)
        self.data['gameData']['gameTime'] = 1918
        self.assertEqual(self.poll([], log)['towers'], [1, 0])

    def test_future_killer_cannot_resolve_past_unidentified_structure(self):
        self.events.append(dict(EventName='TurretKilled', EventTime=50, TurretKilled='opaque'))
        extra = [dict(EventName='TurretKilled', EventTime=90,
                      TurretKilled='opaque', KillerName='private0')]
        self.assertIsNone(self.poll(extra)['towers'])

    def test_named_turret_owners_without_player_kills(self):
        self.data['gameData']['gameTime'] = 1918
        self.data['allPlayers'][0]['scores'] = dict(kills=30)
        rows = [dict(EventName='TurretKilled', EventTime=1700+100*i,
                     TurretKilled=f'Turret_TOrder_L1_P{i+1}_123_0_456')
                for i in range(6)]
        extra = list(reversed(rows)) + rows * 2
        hud = self.poll(extra)
        self.assertEqual(hud['towers'], [0, 3])
        self.assertIn('towers', hud['partial'])
        extra.append(dict(EventName='TurretKilled', EventTime=1701,
                          TurretKilled='Turret_TChaos_L0_P1_123_0_456'))
        self.assertEqual(self.poll(extra)['towers'], [1, 3])
        groups = event_summary(extra)['turrets']
        self.assertEqual(groups['T1'], [[3, 1]]*6)
        self.assertEqual(groups['T2'], [[1, 1]])
        self.assertFalse(groups['other'])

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
        with urlopen(server.address+'/overlay',timeout=2) as r:
            self.assertEqual(json.load(r)['syncTimers'], {'용':240,'바론':1140})
        server.state.reset_samples()
        server.state.accept(dict(clock=60,blue_kills=1,red_kills=2),2,extract(self.data))
        self.assertEqual(read()['timers']['용'],240)
        server.state.hide()
        self.assertIsNone(read())
        with urlopen(server.address+'/overlay',timeout=2) as r:
            self.assertNotIn('syncTimers', json.load(r))
