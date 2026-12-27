from unittest import TestCase
from unittest.mock import patch
from result_import import matches,load_stats


class Result(TestCase):
    def test_validate(self):
        teams=[[dict(champion=1,kills=2,deaths=0,assists=3,gold=500,damage=100)]*5]*2
        with patch('result_import.summarize',return_value=teams),patch(
                'result_import.read',side_effect=[{},[dict(id=1,name='애니')]]):
            data=load_stats()
        self.assertEqual(data[0][0]['name'],'애니')
        self.assertTrue(matches(data,dict(blue_kills=10,red_kills=10)))
        self.assertFalse(matches(data,dict(blue_kills=11,red_kills=10)))
