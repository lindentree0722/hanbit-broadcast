from unittest import TestCase
from broadcast_state import BroadcastState
from graphics_config import default


class SessionTest(TestCase):
    def test_rematch(self):
        state=BroadcastState()
        labels,_=state.result_input()
        frame=dict(clock=936,blue_kills=10,red_kills=3)
        state.accept(frame,0,dict(lineup=[[],[]]))
        state.set_manual(frame)
        state.publish_draft(labels,['Ahri']+['']*19)
        state.publish_result(labels,0,frame)
        state.choose_mvp(state.mvp_context()[1],dict(name='A'))
        state.set_labels(labels,next_match=True)
        self.assertFalse(state.accept(frame,0))
        self.assertFalse(state.accept(frame,1))
        self.assertIsNone(state.snapshot()['output'])
        self.assertIsNone(state.last_lineup())
        self.assertIsNone(state.scene_data(default())['result'])
        self.assertIsNone(state.mvp_card(None))
        self.assertFalse(any(state.draft_input()[1]))
        state.resume_auto()
        self.assertFalse(state.accept(frame,1))
        self.assertTrue(state.accept(dict(clock=1,blue_kills=0,red_kills=0),2))

    def test_correction(self):
        state=BroadcastState()
        state.accept(dict(clock=94,blue_kills=1,red_kills=0),0)
        state.set_labels(['A','B','FINAL'])
        self.assertEqual(state.snapshot()['output']['clock'],94)
