from unittest import TestCase
from unittest.mock import Mock, patch
from threading import Event
import obs_replay as r


class ReplayTest(TestCase):
    def setUp(self):
        self.c=Mock(saved_path='old')
        self.scene='match'
        self.c.scenes.side_effect=lambda:dict(current=self.scene)
        self.states=iter(['PLAYING','ENDED'])
        self.cancel=Event()
        def request(name,data=None):
            if name=='GetSceneItemList':
                return dict(sceneItems=[dict(sourceName=n,inputKind=k,sceneItemEnabled=True)
                    for n,k in [(r.MEDIA,'ffmpeg_source'),(r.BADGE,'browser_source')]])
            if name=='GetReplayBufferStatus':
                return dict(outputActive=True)
            if name=='SaveReplayBuffer':
                self.assertIsNone(self.c.saved_path)
                self.c.saved_path=__file__
            if name=='SetCurrentProgramScene':
                self.scene=data['sceneName']
            if name=='GetMediaInputStatus':
                return dict(mediaState='OBS_MEDIA_STATE_'+next(self.states))
        self.c._request.side_effect=request

    def test_return(self):
        r.play(self.c,'match',self.cancel)
        self.assertEqual(self.scene,'match')
        self.assertEqual(sum(a.args[0]=='SetCurrentProgramScene' for a in self.c._request.call_args_list),2)

    def test_manual(self):
        def states():
            self.scene='break'
            yield 'PLAYING'
        self.states=states()
        r.play(self.c,'match',self.cancel)
        self.assertEqual(self.scene,'break')

    def test_error(self):
        self.states=iter(['ERROR'])
        with self.assertRaises(r.ReplayError):
            r.play(self.c,'match',self.cancel)
        self.assertEqual(self.scene,'match')

    def test_missing(self):
        with patch.object(r.Path,'is_file',return_value=False), self.assertRaises(r.ReplayError):
            r.play(self.c,'match',self.cancel)
        self.assertEqual(self.scene,'match')

    def test_cancel(self):
        def states():
            self.cancel.set()
            yield 'PLAYING'
        self.states=states()
        r.play(self.c,'match',self.cancel)
        self.assertEqual(self.scene,'match')

    def test_saved_event(self):
        import json
        from obs_control import OBSClient
        c=OBSClient()
        c.ws=Mock()
        c.ws.recv.side_effect=[json.dumps(dict(op=5,d=dict(eventType='ReplayBufferSaved',
            eventData=dict(savedReplayPath='new.mkv')))),json.dumps(dict(op=7,d={}))]
        c._receive(7)
        self.assertEqual(c.saved_path,'new.mkv')

    def test_native_blocks_clip_and_releases(self):
        from obs_panel import OBSPanel
        from timeline import Timeline
        panel=OBSPanel.__new__(OBSPanel)
        panel.timeline=Timeline()
        panel.status=Mock()
        panel.submit=Mock()
        panel.timeline.sample(100)
        panel.timeline.sample(85)
        self.assertTrue(panel.native_active())
        panel.clip('clip')
        panel.submit.assert_not_called()
        panel.timeline.sample(101)
        self.assertTrue(panel.native_active())  # return transition
        panel.timeline.enable(False)
        self.assertFalse(panel.native_active())
