"""Offline replay audit. Report observation windows, never infer unobserved kills."""
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import sys

KINDS = ('DragonKill','HeraldKill','HordeKill','BaronKill','ChampionKill','Multikill','TurretKilled')


def valid_list(values, length):
    return (isinstance(values,list) and len(values)==length and
            all(type(n) is int and 0<=n<=1000000 for n in values))


def seconds(t):
    return type(t) in (int,float) and 0<=t<=86400 and isfinite(t)


def analyze(lines):
    header=json.loads(next(lines,'{}'))
    if not isinstance(header,dict) or header.get('version')!=1 or header.get('order')!=list(KINDS):
        raise ValueError('지원하지 않는 기록 형식')
    counts=Counter()
    peak=[0]*len(KINDS)
    warnings=[]
    first_at=last_at=None
    active={}
    anchors={}
    def mark(code, at):
        if code not in active:
            active[code]=dict(issue=code,start=at,end=at,samples=0)
            warnings.append(active[code])
        active[code].update(end=at,samples=active[code]['samples']+1)

    for line in lines:
        try:
            row=json.loads(line)
        except ValueError:
            row=None
        if isinstance(row,dict) and row.get('waiting') is True:
            counts['waiting']+=1
            active.clear()
            anchors.clear()
            continue
        if (not isinstance(row,dict) or not seconds(row.get('t'))
                or not valid_list(row.get('kills'),2) or not valid_list(row.get('merged'),len(KINDS))):
            counts['unreadable']+=1
            active.clear()
            anchors.clear()
            continue
        at=row['t']
        if first_at is None:
            first_at=at
        if last_at is not None and at<last_at-.5:
            counts['rewinds']+=1
            active.clear()
            anchors.clear()
        last_at=at
        counts['samples']+=1
        flags=set()
        merged=row['merged']
        peak=[max(a,b) for a,b in zip(peak,merged)]
        for name in ('all','extra'):
            raw=row.get(name)
            if not valid_list(raw,len(KINDS)):
                flags.add(name+'_unavailable')
            elif raw[4]>merged[4]:
                counts[name+'_max_duplicate_kills']=max(counts[name+'_max_duplicate_kills'],raw[4]-merged[4])
        if sum(row['kills'])!=merged[4]:
            flags.add('kill_count_mismatch')
        inv,other=row.get('inventory'),row.get('playerlist')
        if isinstance(inv,dict) and isinstance(other,dict):
            if inv.get('eye')!=other.get('eye'):
                flags.add('eye_disagreement')
        if isinstance(inv,dict) and inv.get('eye') in ('ORDER','CHAOS'):
            counts['eye_visible_samples']+=1
        hud=row.get('overlay')
        if not isinstance(hud,dict) or hud.get('replay') is True or not seconds(hud.get('clock')):
            anchors.clear()
        if not isinstance(hud,dict):
            counts['overlay_unavailable']+=1
        elif hud.get('replay') is True:
            counts['replay_samples']+=1
        elif seconds(hud.get('clock')):
            counts['clock_comparisons']+=1
            clock=hud['clock']
            timers=hud.get('timers')
            vision=hud.get('vision')
            timers=timers if isinstance(timers,dict) else {}
            vision=vision if isinstance(vision,dict) else {}
            visible={}
            for slot,key in (('dragon','용'),('baron','바론'),('elder','장로'),
                             ('grubs',None),('herald',None)):
                left=timers.get(key)
                if not seconds(left):
                    left=vision.get(slot)
                if seconds(left) and left>0:
                    visible[slot]=clock+left
            for slot,deadline in visible.items():
                counts[slot+'_samples']+=1
                if slot in anchors:
                    prior,stamp=anchors[slot]
                    if 0<=clock-stamp<=3 and prior>clock+3 and abs(deadline-prior)>3:
                        flags.add(slot+'_deadline_jump')
            anchors={k:(v,clock) for k,v in visible.items()}
            if abs(int(at)-hud['clock'])>2:
                flags.add('clock_offset_over_2s')
        else:
            counts['overlay_clock_hidden']+=1
        for key in set(active)-flags:
            del active[key]
        for key in sorted(flags):
            mark(key,at)
    return dict(first=first_at,last=last_at,counts=dict(counts),
                peak_counts=dict(zip(KINDS,peak)) if first_at is not None else None,
                windows=warnings)


def show(path):
    with path.open(encoding='utf-8-sig') as source:
        r=analyze(source)
    c=r['counts']
    if r['first'] is None:
        print('No valid 5v5 samples. Waiting:',c.get('waiting',0),'Unreadable:',c.get('unreadable',0))
        return
    print('Valid samples:',c['samples'],'Rewinds:',c.get('rewinds',0),
          'Compared HUD clocks:',c.get('clock_comparisons',0))
    print('Peak observed counts (0 means not observed):',r['peak_counts'])
    print('Diagnostics:',c)
    print('Review windows:',len(r['windows']))
    for window in r['windows'][:20]:
        print('{issue}  {start}s -> {end}s  ({samples} samples)'.format(**window))


if __name__=='__main__':
    try:
        path=Path(sys.argv[1]) if len(sys.argv)>1 else max(
            Path.cwd().glob('Hanbit-Replay-*.jsonl'),key=lambda p:p.stat().st_mtime)
        show(path)
    except (ValueError,OSError):
        print('No readable replay file. Supply a Hanbit-Replay-*.jsonl file.')
        sys.exit(1)
