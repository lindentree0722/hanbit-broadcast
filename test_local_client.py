from unittest import TestCase
from unittest.mock import patch
from local_client import read, Unavailable


class LocalClient(TestCase):
    @patch('local_client.http.client.HTTPSConnection')
    def test_read(self,client):
        with patch('local_client.Path.is_absolute',return_value=True), patch(
                'local_client.Path.read_text',return_value='LeagueClient:12:12345:example:https'):
            conn=client.return_value
            response=conn.getresponse.return_value
            response.status=200
            response.read.return_value=b'{}'
            self.assertEqual(read('draft'),{})
            self.assertEqual(client.call_args.args,('127.0.0.1',12345))
            self.assertEqual(conn.request.call_args.args,('GET','/lol-champ-select/v1/session'))
            response.status=302
            with self.assertRaises(Unavailable):
                read('result')
            self.assertEqual(conn.close.call_count,2)
            with self.assertRaises(KeyError):
                read('other')
