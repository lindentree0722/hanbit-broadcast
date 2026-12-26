"""Read-only camera comparison for the local League spectator client."""
import http.client
import json
import re
import ssl


def get(path):
    client = http.client.HTTPSConnection("127.0.0.1", 2999, timeout=3,
                                         context=ssl._create_unverified_context())
    try:
        client.request("GET", path)
        response = client.getresponse()
        if response.status != 200:
            raise ValueError("API unavailable")
        return json.loads(response.read(4000000))
    finally:
        client.close()


def schema_summary(spec):
    paths = {k: v for k, v in spec["paths"].items() if k.startswith("/replay/")}
    if "/replay/render" not in paths:
        raise ValueError("missing replay schema")
    fields = set()
    seen = set()

    def walk(obj):
        if isinstance(obj, list):
            for item in obj:
                walk(item)
        elif isinstance(obj, dict):
            ref = obj.get("$ref", "")
            if ref.startswith("#/") and ref not in seen:
                seen.add(ref)
                node = spec
                for token in ref[2:].split("/"):
                    node = node[token.replace("~1", "/").replace("~0", "~")]
                walk(node)
            for key, val in obj.get("properties", {}).items():
                if not val.get("readOnly") and re.search("camera|player|champion|select|target|follow|focus|spectat|attach|team", key, re.I):
                    fields.add(key)
            for key, val in obj.items():
                if key not in ("responses", "examples", "example"):
                    walk(val)

    for endpoint in paths.values():
        walk(endpoint.get("post", {}))
    return {"paths": sorted(paths), "postCandidates": sorted(fields)}


def compare(rows):
    missing = object()
    keys = set().union(*(row.keys() for row in rows))
    changed, repeat = [], []
    for key in sorted(keys):
        vals = [row.get(key, missing) for row in rows]
        if any(v != vals[0] for v in vals[1:]):
            changed.append(key)
        if all(v is not missing for v in vals[2:]) and vals[2] == vals[4] != vals[3]:
            repeat.append(key)
    return {"changed": changed, "oneTwoOneCandidates": repeat,
            "camera": [[row.get("cameraMode"), row.get("cameraAttached")] for row in rows]}


def main():
    report = {"schema": "unavailable"}
    for path in ("/swagger/v3/openapi.json", "/swagger/v2/swagger.json"):
        try:
            report["schema"] = schema_summary(get(path))
            break
        except Exception:
            continue
    rows = []
    try:
        pid = get("/replay/game")["processID"]
        for key in ("D", "S", "1", "2", "1"):
            input(f"롤 관전 창에서 [{key}] 선택 → 화면 확인 → 이 창으로 돌아와 Enter ")
            row = get("/replay/render")
            if not isinstance(row, dict) or not row or get("/replay/game")["processID"] != pid:
                raise ValueError("session changed")
            rows.append(row)
        report.update(compare(rows))
    except (KeyboardInterrupt, EOFError):
        return
    except Exception:
        report["error"] = "관전 연결 또는 경기 변경 확인 후 재시도"
    print(json.dumps(report, ensure_ascii=False))
    input("위 결과를 복사한 후 Enter로 종료 ")


if __name__ == "__main__":
    main()
