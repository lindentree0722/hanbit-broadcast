"""Program-output replay. Only the dedicated scene is managed."""
import time
from pathlib import Path

SCENE = "한빛제 · REPLAY"
MEDIA = SCENE + " 영상"
BADGE = SCENE + " 배지"
SOURCE = {"inputName": MEDIA}


class ReplayError(Exception):
    pass


def validate(client):
    items = client._request("GetSceneItemList", {"sceneName":SCENE})["sceneItems"]
    if len(items)!=2 or {(i["sourceName"],i.get("inputKind")) for i in items
                         if i.get("sceneItemEnabled")} != {(MEDIA,"ffmpeg_source"),(BADGE,"browser_source")}:
        raise ReplayError("전용 REPLAY 장면의 영상·배지 소스를 확인하세요")


def prepare(client):
    req = client._request
    if req("GetStreamStatus")["outputActive"]:
        raise ReplayError("송출 전에 리플레이 장면을 준비하세요")
    scenes = client.scenes()["scenes"]
    if SCENE in scenes:
        validate(client)
        return
    names = set(scenes)|{i["inputName"] for i in req("GetInputList")["inputs"]}
    if names.intersection((SCENE,MEDIA,BADGE)):
        raise ReplayError("전용 리플레이 이름 충돌")
    if not {"browser_source","ffmpeg_source"}.issubset(req("GetInputKindList")["inputKinds"]):
        raise ReplayError("OBS 미디어 및 브라우저 소스 필요")
    video = req("GetVideoSettings")
    w,h = video["baseWidth"],video["baseHeight"]
    req("CreateScene",dict(sceneName=SCENE))
    def add(name,kind,settings):
        return req("CreateInput",dict(sceneName=SCENE,inputName=name,inputKind=kind,
                                      sceneItemEnabled=True,inputSettings=settings))
    item = add(MEDIA,"ffmpeg_source",dict(is_local_file=True,looping=False,
                                         restart_on_activate=True,close_when_inactive=True))
    req("SetInputMute",dict(SOURCE,inputMuted=True))
    req("SetSceneItemTransform",dict(sceneName=SCENE,sceneItemId=item["sceneItemId"],
        sceneItemTransform=dict(boundsType="OBS_BOUNDS_SCALE_INNER",boundsWidth=w,boundsHeight=h,
                                positionX=0,positionY=0,alignment=5)))
    add(BADGE,"browser_source",dict(url="http://127.0.0.1:8765/replay-badge",width=w,height=h,
                                   shutdown=True,restart_when_active=True))
    validate(client)


def start(client):
    if not client._request("GetReplayBufferStatus")["outputActive"]:
        client._request("StartReplayBuffer")


def play(client, live, cancel):
    req = client._request
    if not live or live==SCENE or client.scenes()["current"]!=live:
        raise ReplayError("송출 중인 경기 장면을 먼저 지정하세요")
    validate(client)
    if not req("GetReplayBufferStatus")["outputActive"]:
        raise ReplayError("리플레이 버퍼를 시작하세요")
    client.saved_path = None
    req("SaveReplayBuffer")
    end = time.monotonic()+8
    while not client.saved_path and time.monotonic()<end:
        if cancel.wait(.15):
            return
        req("GetReplayBufferStatus")
    path = client.saved_path
    if not path or not Path(path).is_file():
        raise ReplayError("새 클립 저장 미확인 · 라이브 유지")
    if cancel.is_set() or client.scenes()["current"]!=live:
        return
    req("SetInputMute",dict(SOURCE,inputMuted=True))
    req("SetInputSettings",dict(SOURCE,inputSettings=dict(local_file=path,is_local_file=True,
        looping=False,restart_on_activate=True,close_when_inactive=True,speed_percent=100),overlay=True))
    if cancel.is_set() or client.scenes()["current"]!=live:
        return
    req("SetCurrentProgramScene",dict(sceneName=SCENE))
    began = time.monotonic()
    running = False
    entered = False
    try:
        while True:
            if not cancel.is_set():
                cancel.wait(.15)
            else:
                time.sleep(.05)
            scene = client.scenes()["current"]
            elapsed = time.monotonic()-began
            if scene!=SCENE:
                if scene==live and not entered and elapsed<2:
                    continue
                return
            entered = True
            if cancel.is_set():
                break
            status = req("GetMediaInputStatus",SOURCE)["mediaState"]
            if status=="OBS_MEDIA_STATE_PLAYING":
                running = True
            if running and status in ("OBS_MEDIA_STATE_ENDED","OBS_MEDIA_STATE_STOPPED"):
                break
            if status=="OBS_MEDIA_STATE_ERROR" or (not running and elapsed>3) or elapsed>35:
                raise ReplayError("재생 상태 오류 · OBS 장면 확인")
    finally:
        if client.ws and client.scenes()["current"]==SCENE:
            req("SetCurrentProgramScene",dict(sceneName=live))
