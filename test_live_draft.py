import unittest
from unittest.mock import Mock
from broadcast_state import BroadcastState
from graphics_config import default
from live_draft import LiveDraft, DraftReader
from local_client import Unavailable


class LiveTest(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = BroadcastState(clock=lambda:self.now)
        self.session = dict(myTeam=[dict(cellId=5,team=200)],
                            theirTeam=[dict(cellId=0,team=100),dict(cellId=1,team=100)],
                            timer=dict(adjustedTimeLeftInPhase=9500),
                            actions=[[dict(type='pick',actorCellId=i,championId=i+1,
                                           completed=i!=5) for i in (0,1,5)],
                                     [dict(type='ban',actorCellId=5,championId=-1,completed=True)]])
        self.request = Mock(side_effect=lambda route:self.session if route=='draft' else
                            [dict(id=1,name='애니'),dict(id=2,name='올라프'),dict(id=6,name='우르곳')])
        self.live = LiveDraft(self.state,DraftReader(self.request))
        self.live.start()

    def poll(self):
        self.live.fetch(self.live.token)
        self.live.apply(*self.live.queue.get())
        return self.state.scene_data(default())

    def test_confirm_swap_cache(self):
        data=self.poll()
        self.assertEqual(data['draft'][:2],('애니','올라프'))
        self.assertEqual(data['draft'][5],'')
        self.assertEqual(data['draft'][15],'-')
        self.session['actions'][0][-1]['completed']=True
        for row,champ in zip(self.session['theirTeam'],[2,1]):
            row['championId']=champ
        data=self.poll()
        self.assertEqual(data['draft'][:2],('올라프','애니'))
        self.assertEqual(data['draft'][5],'우르곳')
        self.assertEqual(self.request.call_count,3)

    def test_stale_manual(self):
        self.live.fetch(self.live.token)
        self.live.pause()
        self.live.start()
        self.live.apply(*self.live.queue.get())
        self.assertFalse(any(self.state.draft_input()[1]))
        self.state.publish_draft(self.state.draft_input()[0],['아리']+['']*19)
        self.assertEqual(self.poll()['draft'][0],'아리')
        self.assertIsNone(self.live.token)

    def test_timer_and_disconnect(self):
        data=self.poll()
        self.assertEqual(data['draftMs'],9500)
        self.now=.5
        self.assertEqual(self.state.scene_data(default())['draftMs'],9000)
        self.now=3
        self.assertNotIn('draftMs',self.state.scene_data(default()))
        self.request.side_effect=Unavailable('draft HTTP 404')
        self.assertEqual(self.poll()['draft'],data['draft'])

    def test_combined_explicit_sides(self):
        self.session['myTeam'].extend(self.session.pop('theirTeam'))
        data = self.poll()
        self.assertEqual(data['draft'][:2], ('애니','올라프'))
        self.assertEqual(data['draft'][15], '-')

    def test_partial(self):
        before=self.poll()['draft']
        self.session['actions']=[]
        self.assertEqual(self.poll()['draft'],before)
        self.session['theirTeam']=[]
        self.assertNotIn('draftMs',self.poll())
        self.assertIn('양 팀',self.live.status)

    def test_full_combined_cells(self):
        self.session['myTeam'] = [dict(cellId=i) for i in reversed(range(10))]
        self.session['theirTeam'] = []
        self.assertEqual(self.poll()['draft'][15], '-')

    def test_alt_team_and_flat_actions(self):
        self.session['actions'] = sum(self.session['actions'], [])
        for row in self.session['myTeam'] + self.session['theirTeam']:
            row['teamId'] = str(row.pop('team'))
        self.assertEqual(self.poll()['draft'][0], '애니')

    def test_diagnostic(self):
        self.session['myTeam'][0]['team']=99
        self.poll()
        self.assertIn('팀 구분 확인 실패',self.live.status)
        self.assertIn('1/2명', self.live.status)
        self.session['myTeam'][0]['team']=200
        self.request.side_effect = [self.session,Unavailable('champions HTTP 404')]
        self.poll()
        self.assertIn('champions HTTP 404',self.live.status)

    def test_compact_codes(self):
        for blue,red in [(1,2),(0,1),('1','2'),('BLUE','RED')]:
            for p in self.session['theirTeam']:
                p['team']=blue
            self.session['myTeam'][0]['team']=red
            data=self.poll()
            self.assertEqual(data['draft'][0],'애니')
            self.assertEqual(data['draft'][15],'-')
            self.assertIn('자동 수신',self.live.status)

    def test_conflicting_cells(self):
        self.session['myTeam'][0]['team']=2
        for p in self.session['theirTeam']:
            p['team']=1
        self.session['theirTeam'][1]['cellId']=6
        self.assertFalse(any(self.poll()['draft']))
        self.assertIn('불일치',self.live.status)

    def test_small_draft_compact_cells(self):
        for n in (1,2,3,4):
            self.session['myTeam']=[dict(team=2,cellId=i+n) for i in range(n)]
            self.session['theirTeam']=[dict(team=1,cellId=i) for i in range(n)]
            self.session['actions']=[[dict(type='pick',actorCellId=0,championId=1,completed=True),
                                      dict(type='ban',actorCellId=n,championId=-1,completed=True)]]
            data=self.poll()
            self.assertEqual(data['draft'][0],'애니')
            self.assertEqual(data['draft'][15],'-')
            self.assertIn('1 블루',self.live.status)

    def test_hover_move_cancel_expire_lock(self):
        action=self.session['actions'][0][-1]
        self.assertNotIn('draftHover',self.poll())
        action['isInProgress']=True
        data=self.poll()
        self.assertEqual(data['draftHover'][5],'6')
        self.assertFalse(data['draft'][5])
        action['championId']=99
        self.assertEqual(self.poll()['draftHover'][5],'99')
        self.now=2
        self.assertNotIn('draftHover',self.state.scene_data(default()))
        action['championId']=0
        self.assertNotIn('draftHover',self.poll())
        action.update(championId=6,completed=True)
        data=self.poll()
        self.assertEqual(data['draft'][5],'우르곳')
        self.assertNotIn('draftHover',data)
