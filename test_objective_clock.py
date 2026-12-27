from unittest import TestCase
from objective_clock import ObjectiveClock

class ClockTest(TestCase):
    def test_anchor(self):
        c = ObjectiveClock()
        for t in (600,600,601):
            c.advance(t)
            v=c.sample(t,dict(pit='herald',herald=900-t,dragon=800-t))
            self.assertEqual('dragon' in v,t==601)
        c.advance(603)
        self.assertTrue(c.skip(603))
        self.assertEqual(c.render(603, {})['dragon'],197)
        self.assertEqual(c.sample(603,dict(dragon=10))['dragon'],197)
        c.advance(588)
        self.assertEqual(c.render(588,{}),{})

    def test_baron_and_pause(self):
        c=ObjectiveClock()
        for t in (1400,1401,1401):
            c.advance(t)
            v=c.sample(t,dict(baron=1750-t))
        self.assertEqual(v['baron'],349)
        c.advance(1402,True)
        self.assertFalse(c.locked)

    def test_baron_notice(self):
        from scoreboard import vision_hud
        effects=dict(replay=False,cue=None)
        values=dict(baron=358)
        self.assertEqual(vision_hud({},values,effects,1420)['feed'][0]['at'],1418)
        self.assertNotIn('feed',vision_hud(dict(timers={'바론':357}),values,effects,1420))
