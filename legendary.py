"""Summoner's Rift completed items. No account identifiers stored."""
from spectator import SIDES, champion_icon, champion_name

# Maintain by itemID, never by the combine cost in playerlist.
LEGENDARY = frozenset({
    2065,2501,2502,2503,2504,2510,2517,2520,2523,
    3003,3004,3011,3026,3031,3032,3033,3036,3041,3046,
    3050,3053,3065,3068,3071,3072,3073,3074,3075,3078,
    3083,3084,3085,3087,3089,3091,3094,3100,3102,3107,3109,
    3110,3115,3116,3118,3119,3121,3124,3135,3137,3139,3142,
    3143,3146,3152,3153,3156,3157,3161,3165,3179,3181,3190,
    3222,3302,3504,3508,3742,3748,3814,4005,4401,4628,4629,
    4633,4645,4646,6333,6609,6610,6616,6617,6620,6621,6631,
    6653,6655,6657,6662,6664,6665,6672,6673,6676,6692,6694,
    6695,6696,6697,6698,6699,
})
# Tear upgrades are the same purchase.
UPGRADE = {3040:3003, 3042:3004, 3121:3119}


class Purchases:
    def __init__(self):
        self.clock = None
        self.high = -1
        self.roster = set()
        self.seen = set()
        self.previous = {}
        self.active = []

    def sample(self, players, clock, blocked=False):
        current, roster = {}, set()
        for p in players:
            side = SIDES.index(p['team'])
            identity = (side, champion_icon(p) or champion_name(p))
            if not identity[1] or identity in roster or not isinstance(p.get('items'),list):
                self.__init__()
                return []
            roster.add(identity)
            for item in p['items']:
                if not isinstance(item,dict):
                    continue
                code = item.get('itemID')
                if type(code) is not int:
                    continue
                base = UPGRADE.get(code,code)
                if base in LEGENDARY:
                    current[identity,base] = dict(side=side, champion=champion_name(p),
                        icon=champion_icon(p), item=code, name=str(item.get('displayName') or code)[:36])
        if roster != self.roster:
            self.high = -1
        blocked = blocked or clock < self.high
        self.high = max(self.high, clock)
        if blocked or roster != self.roster or self.clock is None or not 0 <= clock-self.clock <= 3:
            self.active = []
            self.seen = self.seen.union(current) if roster == self.roster else set(current)
        else:
            self.active = [a for a in self.active if clock-a['at'] < 4]
            for key in current:
                if key in self.previous and key not in self.seen:
                    self.active.append(dict(current[key],at=clock))
                    self.seen.add(key)
        self.previous, self.roster, self.clock = current, roster, clock
        return list(self.active)
