from unittest import TestCase
from legendary import Purchases

def player(*ids):
    return dict(team='ORDER',championName='아리',rawChampionName='game_character_displayname_Ahri',
                items=[dict(itemID=i,displayName=str(i)) for i in ids])

class PurchaseTest(TestCase):
    def test_new(self):
        p=Purchases()
        self.assertFalse(p.sample([player(1036,3004)],40))
        self.assertFalse(p.sample([player(3042,3047,1036)],41))
        self.assertFalse(p.sample([player(3042,3047,3078)],42))
        a=p.sample([player(3078,3042,3047)],43)
        self.assertEqual([x['item'] for x in a],[3078])
        self.assertEqual(a[0]['icon'],'Ahri')
        self.assertFalse(p.sample([player(3078)],45,True))
        self.assertFalse(p.sample([player(3078)],46))

    def test_rewind_and_expiry(self):
        p=Purchases()
        for t in range(30):
            a=p.sample([player(3078) if t>=10 else player()],t)
            self.assertEqual(bool(a),11<=t<18)
        for t in range(8,33):
            self.assertFalse(p.sample([player(3078) if t>=10 else player()],t))

    def test_seek(self):
        p=Purchases()
        for t in (1,2,50,51,52):
            self.assertFalse(p.sample([player(3089) if t>=50 else player()],t))

    def test_portrait_slots(self):
        from legendary import portrait_slots,ROLES
        rows=[dict(team=t,position=r) for r in reversed(ROLES) for t in ('CHAOS','ORDER')]
        slots=portrait_slots(rows)
        self.assertEqual([slots[id(p)] for p in rows],[9,4,8,3,7,2,6,1,5,0])
        for p in rows:
            p.pop('position')
        self.assertEqual([portrait_slots(rows)[id(p)] for p in rows],[5,0,6,1,7,2,8,3,9,4])

    def test_recent_items(self):
        p=Purchases()
        for t in range(22):
            p.sample([player(3078) if t>=10 else player()],t)
        self.assertFalse(p.active)
        self.assertEqual([e['item'] for e in p.recent],[3078])
        p.sample([player(3078)],131)
        self.assertEqual(len(p.recent),1)
        p.__init__()
        self.assertFalse(p.recent)
