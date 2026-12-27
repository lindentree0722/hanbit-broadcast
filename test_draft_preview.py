from unittest import TestCase
from unittest.mock import patch
from draft_preview import preview


class Import(TestCase):
    @patch('draft_preview.snapshot',return_value=([1,None,'-']+[None]*17,9100))
    def test_preview(self,_):
        with patch('draft_preview.read',side_effect=[{},[dict(id=1,name='애니')]]):
            values,left=preview()
            self.assertEqual(values[:3],['애니','','-'])
            self.assertEqual(left,9100)
        with patch('draft_preview.read',side_effect=[{},[]]):
            with self.assertRaises(KeyError):
                preview()
