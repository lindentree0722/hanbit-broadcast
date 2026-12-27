import math
import re
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
from scoreboard import Board


class BroadcastStyleTest(unittest.TestCase):
    def test_shared_transition(self):
        with ThreadingHTTPServer(('127.0.0.1', 0), Board) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = 'http://127.0.0.1:%d' % server.server_port
            try:
                for path in ['/', '/draft', '/graphics?screen=transition']:
                    with urlopen(url + path, timeout=2) as response:
                        html = response.read().decode()
                        self.assertIn('href="/broadcast.css"', html)
                        if path != '/draft':
                            self.assertIn('id="curtain"', html)
                with urlopen(url + '/broadcast.css', timeout=2) as response:
                    self.assertEqual(response.headers.get_content_type(), 'text/css')
                    css = response.read().decode()
            finally:
                server.shutdown()

        # Local positive Y projects toward the bottom left after rotation.
        frames = css.split('@keyframes rise')[1].split('@keyframes clear')[0]
        self.assertEqual(re.findall(r'translateY\((.*?)\)', frames), ['100%', '0', '-100%'])
        angle = math.radians(float(re.search(r'rotate\(([\d.]+)deg', frames)[1]))
        self.assertTrue(0 < angle < math.pi / 2)
        width, height = map(float, re.search(r'width:([\d.]+)rem;height:([\d.]+)rem', css.split('#curtain article{')[1]).groups())
        self.assertGreater(width, 100*math.cos(angle) + 56.25*math.sin(angle))
        self.assertGreater(height, 100*math.sin(angle) + 56.25*math.cos(angle))
