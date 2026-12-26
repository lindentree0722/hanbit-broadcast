"""Opt-in addition of dedicated scenes. No source deletion or capture selection."""
from obs_control import OBSError

SLOTS = ("대기", "밴픽", "경기", "결과", "MVP")
NAMES = tuple("한빛제 · " + slot for slot in SLOTS)
URLS = ("/graphics?screen=waiting", "/draft", "/", "/graphics?screen=result",
        "/graphics?screen=mvp")


def setup(client):
    request = client._request
    if request("GetStreamStatus").get("outputActive") is not False:
        raise OBSError("방송 중에는 장면을 추가할 수 없습니다")
    if "browser_source" not in request("GetInputKindList")["inputKinds"]:
        raise OBSError("OBS 브라우저 소스를 사용할 수 없습니다")
    video = request("GetVideoSettings")
    width, height = video["baseWidth"], video["baseHeight"]
    if any(type(x) is not int or x <= 0 for x in (width, height)):
        raise OBSError("OBS 캔버스 크기를 확인하세요")
    existing = set(client.scenes()["scenes"])
    inputs = {item["inputName"] for item in request("GetInputList")["inputs"]}
    for name in NAMES:
        source = name + " UI"
        if name in existing:
            items = request("GetSceneItemList", {"sceneName": name})["sceneItems"]
            if not any(i.get("sourceName") == source and i.get("inputKind") == "browser_source"
                       for i in items):
                raise OBSError(name + " 장면 이름이 이미 사용 중입니다 · 기존 장면을 보존했습니다")
        elif name in inputs or source in inputs or source in existing:
            raise OBSError(name + " 소스 이름 충돌 · 기존 소스를 확인하세요")
    for name, path in zip(NAMES, URLS):
        if name in existing:
            continue
        request("CreateScene", {"sceneName": name})
        request("CreateInput", {"sceneName": name, "inputName": name + " UI",
                "inputKind": "browser_source", "sceneItemEnabled": True,
                "inputSettings": {"url": "http://127.0.0.1:8765" + path,
                                  "width": width, "height": height, "is_local_file": False}})
    result = client.scenes()
    if not set(NAMES).issubset(result["scenes"]):
        raise OBSError("일부 장면 생성 미확인 · OBS에서 확인하세요")
    return result
