"""Synthetic observer packets. No live network or local game required."""
import json
import unittest
from unittest.mock import Mock, patch

from live_events import Decoder, LiveEvents, convert, supplement
from spectator import extract
from scoreboard import read_game


def packet(monster='SRU_Dragon_Chemtech', team='Order', ident=1, event='OnNeutralMinionKill'):
    return dict(eventname=event,other=monster,sourceTeam=team,otherID=ident,source='private-name')


def data(at=501, events=()):
    return dict(gameData=dict(gameTime=at), activePlayer={'error':'observer'},
                allPlayers=[dict(team=s, rawChampionName='game_character_displayname_'+c,
                    summonerName='private-'+s, scores={'kills':0})
                    for s,c in [('ORDER','Ahri'),('CHAOS','Garen')]],
                events={'Events':list(events)})


class LiveEventsTest(unittest.TestCase):
    def test_fragmentation_and_adjacent_json(self):
        decoder=Decoder()
        a,b=packet(),packet('SRU_Horde',ident=2)
        a['extra']='문자 } { "'
        raw=(json.dumps(a,ensure_ascii=False)+'\r\n'+json.dumps(b)).encode()
        found=[]
        for i in range(0,len(raw),3):
            found.extend(decoder.feed(raw[i:i+3]))
        self.assertEqual(found,[a,b])

    def test_whitelist_and_privacy(self):
        self.assertEqual(convert(packet(),500),
            dict(EventName='DragonKill',DragonType='Chemtech',KillerTeam='ORDER',EventTime=500,liveEstimated=True))
        self.assertIsNone(convert(packet(event='OnDamage'),500))
        self.assertIsNone(convert(packet('SRU_Horde',ident=None),500))
        self.assertIsNone(convert(packet('SRU_Dragon_Unknown'),500))
        self.assertIsNone(convert(packet(team='neutral'),500))
        self.assertEqual(convert(packet('SRU_RiftHerald'),900)['EventName'],'HeraldKill')
        self.assertEqual(convert(packet('SRU_Baron'),1300)['EventName'],'BaronKill')

    def test_grubs_same_second_and_duplicate_notices(self):
        live=LiveEvents()
        for i in (1,1,2,3):
            live.record(packet('SRU_Horde',team='Chaos' if i==3 else 'Order',ident=i),500)
        self.assertEqual(len(live.rows),3)
        self.assertEqual(extract(data(events=live.rows))['grubs'],[2,1])

    def test_missing_events_are_filled_individually(self):
        live=LiveEvents()
        live.record(packet(),350)
        live.record(packet('SRU_Dragon_Fire',team='Chaos'),700)
        live.record(packet('SRU_Horde',ident=11),500)
        live.record(packet('SRU_Horde',ident=12),500)
        raw=[dict(EventName='DragonKill',EventTime=351,DragonType='Chemtech',KillerTeam='ORDER'),
             dict(EventName='HordeKill',EventTime=499.6,EventID=4,KillerTeam='ORDER')]
        rows,added=supplement(raw,live.rows,data())
        self.assertTrue(added)
        self.assertEqual(len(rows),4)
        hud=extract(data(701,rows),partial=True)
        self.assertEqual(hud['dragons'],[['Chemtech'],['Fire']])
        self.assertEqual(hud['grubs'],[2,None])
        # A late exact-time API event must replace its live counterpart.
        raw.append(dict(EventName='HordeKill',EventTime=500.1,EventID=5,KillerTeam='ORDER'))
        rows,_=supplement(raw,live.rows,data())
        self.assertEqual(len(rows),4)
        self.assertEqual(sum(e.get('liveEstimated',False) for e in rows),1)

    def test_grub_api_renumber_and_cache(self):
        from spectator import merge_events, ObjectiveLog
        a=dict(EventName='HordeKill',EventTime=500,EventID=7,KillerTeam='ORDER')
        b=dict(a,EventID=8,KillerTeam='CHAOS')
        changed=[dict(a,EventID=17),dict(b,EventID=18)]
        self.assertEqual(len(merge_events([a,b],changed)),2)
        log=ObjectiveLog()
        self.assertEqual(len(log.combine(data(),[a,b])),2)
        self.assertEqual(len(log.combine(data(),changed)),2)
        self.assertEqual(len(log.combine(data(),[])),2)

    def test_conflicting_dragon_prefers_api_and_team_fill(self):
        raw=[dict(EventName='DragonKill',DragonType='Fire',EventTime=351)]
        live=[convert(packet(),350)]
        self.assertEqual(supplement(raw,live,data()),(raw,False))
        raw[0]['DragonType']='Chemtech'
        rows,added=supplement(raw,live,data())
        self.assertFalse(added)
        self.assertEqual(rows[0]['KillerTeam'],'ORDER')

    def test_only_observer_connects_and_seek_filters(self):
        now=[0]
        sock=Mock()
        sock.recv.side_effect=[json.dumps(packet()).encode(),BlockingIOError()]
        connector=Mock(return_value=sock)
        live=LiveEvents(clock=lambda:now[0],connect=connector)
        playing=data(349)
        playing['activePlayer']={'riotId':'private'}
        self.assertEqual(live.sample(playing),[])
        connector.assert_not_called()
        live.sample(data(349))
        connector.assert_called_once_with(('127.0.0.1',34243),timeout=.08)
        now[0]=1
        rows=live.sample(data(350))
        self.assertEqual(len(rows),1)
        self.assertEqual(live.sample(data(330),blocked=True),[])
        sock.close.assert_called_once()
        self.assertEqual(len(live.sample(data(350),blocked=True)),1)
        # Reset means a new instance, no old records.
        self.assertEqual(LiveEvents().rows,[])

    def test_connection_failure_is_nonfatal_and_throttled(self):
        now=[0]
        connector=Mock(side_effect=ConnectionRefusedError())
        live=LiveEvents(clock=lambda:now[0],connect=connector)
        self.assertEqual(live.sample(data(350)),[])
        now[0]=1
        self.assertEqual(live.sample(data(351)),[])
        self.assertEqual(live.status,'연결 대기')
        connector.assert_called_once()

    def test_read_game_integration(self):
        source=data(351)
        live=Mock()
        live.sample.return_value=[convert(packet(),350)]
        live.status='연결됨'
        with patch('scoreboard._read_api',side_effect=[source,source['events']]):
            result=read_game(live=live)
        self.assertEqual(result['hud']['dragons'],[['Chemtech'],[]])
        self.assertEqual(result['hud']['timers']['용'],299)
        self.assertEqual(result['hud']['liveEvents']['count'],1)
        self.assertNotIn('private-',json.dumps(result))

    def test_audit_delayed_api(self):
        audit={}
        raw=[dict(EventName='DragonKill',DragonType='Fire',EventTime=358)]
        rows, added=supplement(raw,[convert(packet(),350)],data(),audit=audit)
        self.assertEqual((rows,added),(raw,False))
        self.assertEqual((audit['conflicts'],audit['maxDelta']),(1,8))
        raw[0]['DragonType']='Chemtech'
        supplement(raw,[convert(packet(),350)],data(),audit=audit)
        self.assertEqual((audit['filled'],audit['matched'],audit['conflicts']),(1,1,0))
        supplement([],[convert(packet(),350)],data(),audit=audit)
        self.assertEqual(audit['supplemented'],1)
        self.assertNotIn('private',str(audit))
