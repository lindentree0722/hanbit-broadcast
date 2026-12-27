"""Validate local broadcast config. It is never saved in the repository."""
import json
import sys
from pathlib import Path

ROOT = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
CONFIG = ROOT / "local" / "graphics.json"
SCREENS = ("waiting", "roster", "bracket", "casters", "result", "mvp", "transition")


def default():
    return dict(stage="한빛제 E-Sports", teams=[{"name":"블루팀","players":[]},
        {"name":"레드팀","players":[]}], start=None, bracket=[], casters=[], result=None, mvp=None)


def validate(obj):
    def label(v, limit=64):
        if not isinstance(v,str) or not v.strip() or len(v)>limit:
            raise ValueError("invalid label")
        return v.strip()
    def number(v, maximum):
        if type(v) is not int or not 0<=v<=maximum: raise ValueError("invalid number")
        return v
    def array(v, limit):
        if not isinstance(v,list) or len(v)>limit: raise ValueError("invalid array")
        return v
    teams=array(obj["teams"],2)
    if len(teams)!=2: raise ValueError("two teams required")
    result=dict(stage=label(obj["stage"]), teams=[dict(name=label(t["name"]),players=[
        dict(name=label(p["name"]),role=label(p["role"]),tier=label(p["tier"]))
        for p in array(t.get("players",[]),5)]) for t in teams])
    start=obj.get("start")
    result["start"]=None if start is None else number(start,4102444800)
    result["bracket"]=[dict(round=label(m["round"]),left=label(m["left"]),
      right=label(m["right"]),status=label(m.get("status","예정"))) for m in array(obj.get("bracket",[]),7)]
    result["casters"]=[label(c) for c in array(obj.get("casters",[]),2)]
    r=obj.get("result")
    result["result"]=None if r is None else dict(winner=number(r["winner"],1),
       kills=[number(r["kills"][i],999) for i in range(2)],clock=number(r["clock"],86400))
    m=obj.get("mvp")
    result["mvp"]=None if m is None else dict(name=label(m["name"]),team=label(m["team"]),
       role=label(m["role"]),note=label(m.get("note","운영진 선정"),100),
       kda=label(m["kda"]) if m.get("kda") else None)
    return result


def load(path=CONFIG):
    try:
        with path.open(encoding="utf-8-sig") as f: return validate(json.load(f))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None
