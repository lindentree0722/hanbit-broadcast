"""Observer inventory evidence, independent of herald last-hit events."""
EYE_ID = 3513
SIDES = ('ORDER', 'CHAOS')


def eye_holder(players):
    """Only accept one unambiguous holder in a complete 5v5 snapshot."""
    if not isinstance(players, list) or len(players) != 10:
        return None
    found = []
    teams = []
    for p in players:
        if not isinstance(p, dict) or not isinstance(p.get('items'), list):
            return None
        teams.append(p.get('team'))
        for item in p['items']:
            if not isinstance(item, dict) or type(item.get('itemID')) is not int:
                return None
            if item['itemID'] == EYE_ID:
                found.append(p)
    if len(found) == 1 and all(teams.count(team) == 5 for team in SIDES):
        return found[0]
    return None


def holder_card(players):
    player = eye_holder(players)
    if not player:
        return None
    name = player.get('championName')
    raw = player.get('rawChampionName')
    if not isinstance(name, str) or not name.strip():
        return None
    icon = raw.split('_')[-1] if isinstance(raw, str) else ''
    from legendary import portrait_slots
    return dict(side=SIDES.index(player['team']), champion=name[:24],
                slot=portrait_slots(players).get(id(player)),
                icon=icon if icon.isascii() and icon.isalnum() and len(icon)<=40 else '')
