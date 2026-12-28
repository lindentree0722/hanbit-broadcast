"""Live custom games and solo practice. Preserve team order in the HUD."""
def sizes(players):
    if not isinstance(players,list) or not players:
        raise ValueError("empty roster")
    counts = [0,0]
    for player in players:
        if not isinstance(player,dict) or player.get('team') not in ('ORDER','CHAOS'):
            raise ValueError("invalid team")
        counts[int(player['team']=='CHAOS')] += 1
    if max(counts)>5:
        raise ValueError("oversized team")
    return tuple(counts)
