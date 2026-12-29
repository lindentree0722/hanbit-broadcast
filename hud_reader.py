"""Local spectator timer recognition. Only numeric data leaves the reader."""
import time
import combat
from pathlib import Path

SLOTS = {'grubs': (0, 0), 'herald': (96, 0), 'baron': (0, 58), 'dragon': (96, 58)}
KINDS = ('Air', 'Water', 'Earth', 'Fire', 'Chemtech', 'Hextech', 'Elder')


def region(width, height):
    scale = height / 1152
    return (width-round(192*scale), height-round(416*scale), width, height-round(300*scale))


def bits(image, threshold, size):
    mask = image.point(lambda v: 255 if v >= threshold else 0)
    box = mask.getbbox()
    if not box or box[3]-box[1] < 10:
        return 0
    mask = mask.crop(box).resize(size)
    return int(''.join('1' if v >= 110 else '0' for v in mask.tobytes()), 2)


def glyph(cell, x):
    base = cell.getpixel((89, 13))
    return bits(cell.crop((x, 3, x+12, 24)), max(112, base+36), (8, 13))


def descriptor(cell, center):
    # HUD is 96x29. Compare brightness structure and central ink colour.
    patch = cell.crop((center-10, 4, center+10, 24))
    shape = patch.convert('L').resize((8, 8)).tobytes()
    rgb = patch.crop((4, 4, 16, 16)).resize((1, 1)).getpixel((0, 0))
    return shape, rgb


def classify(feature, icons):
    shape, rgb = feature
    if max(shape)-min(shape) < 42:
        return None
    scores = {}
    for key, (ref, color) in icons.items():
        detail = sum(abs(a-b) for a,b in zip(shape,ref))/64
        tint = sum(abs(a-b) for a,b in zip(rgb,color))/3
        scores[key] = detail + .8*tint
    ranked = sorted(scores, key=scores.get)
    if ranked and scores[ranked[0]] < 32 and (len(ranked)==1 or
            scores[ranked[1]]-scores[ranked[0]] > 7):
        return ranked[0]
    return None

# Normalized stroke descriptors, 8x13 per digit.
DIGITS = {
    0: (0x3c7ec6c3c3c3c3c3c3c3c67e3c,),
    1: (0xe7fe707070707070707070706,0x1e7fcc07070707070707070707,),
    2: (0x3c7e43030202060c18306040ff,0x7ee2820202060c18382060ffc0,),
    3: (0x187e420202061c06020303c77e,0x38fe820303021e06030303c27c,0x7c46020202061c06030382fe38,0x7c62020202061c02030383fe3c,),
    4: (0x70f0101010101010101810101,0x2060e0e1212222242c2ff0602,0x6060c0e1236266644c6ff0600,0x60c0c1a36262646c4c6ff0204,0x60c0c1e12362666c4c6ff0600,0x60e0e1e1636264646c6ff0606,),
    5: (0x7e7f4040407e7e03030303e67e,0xfffec0c0c0fe8203030383fe78,),
    6: (0xc08103020707ec2c3c3c3e63c,),
    7: (0x7fff020206040c0c0818103020,),
    8: (0x3c7ec2c242667c46c383c3fe7c,),
    9: (0x187e43c3c3437e3e0404081030,0x3c7ec3c1c3437e1e0404081030,0x3c7ec3c3c3c3fe3e040c081030,0x7ee3c3c3c3c37e04040c181030,),
}

# Aggregate HUD features only. No game screenshots are stored.
ICONS = {
    'Air': (bytes.fromhex('715e253431507470716743921a405173726a41d2429c47666e3e7bab47d7624f426f8049a4b8343c45912560563565443c530a2847856d47592417363a272867'), (98, 121, 129)),
    'Earth': (bytes.fromhex('7073443e3556746f6e4537a588255c75422c219475142f59317c1d643c3c6e392e793f2519606539274a57061d692f3f58243d152c34306672592019182d656f'), (82, 64, 53)),
    'Fire': (bytes.fromhex('6f74522a3c6672706e693b73634576714a224d762e3063713779672c604e28572f823f7049586c3d3c5c5643375e443e5a2a684e533c31666d3e255334346c72'), (126, 67, 33)),
    'Water': (bytes.fromhex('716e58373b386371642f4aa1a09642623f73a3375bd792413eb98d48296e933e37a3acb39134693d38679d9c953356395a2b546b42151d48705728231f22506a'), (96, 136, 127)),
    'Hextech': (bytes.fromhex('6e706a3a295e716f706b397d663e72706c366f5470514670315e56564f5e4847215a2f181347453556254f2a403c2a6672552549332c657170734a1027627170'), (53, 78, 86)),
    'Chemtech': (bytes.fromhex('6f725936254e736f724037ae89396270613fa27aa5903b714e31993487621e6330645e66264e583c2d776b4e465a4332451f3226281e27586d5d41131650656f'), (88, 114, 50)),
    'Elder': (bytes.fromhex('725b332031336c70713975295d5c527355478b686492326a3784b2afa8bb4b4e317e7d817b8d5844414a536f6d52315a5d27347860232e717034182a211a4b75'), (131, 120, 150)),
}


def digit(mask):
    if not mask:
        return None
    ranked = sorted((min((mask ^ variant).bit_count() for variant in variants), n)
                    for n, variants in DIGITS.items())
    return ranked[0][1] if ranked[0][0] <= 22 and ranked[1][0]-ranked[0][0] >= 3 else None


def read_strip(strip, icons=ICONS):
    rgb = strip.convert('RGB').resize((192, 116))
    strip = strip.convert('L').resize((192, 116))
    result = {}
    for name, (x,y) in SLOTS.items():
        cell = strip.crop((x,y,x+96,y+29))
        threshold = max(112, cell.getpixel((89,13))+36)
        if any(cell.crop((54,j,59,j+6)).getextrema()[1] < threshold for j in (6,15)):
            continue
        digits = [digit(glyph(cell,i)) for i in (41,60,72)]
        if None in digits or digits[1] >= 6:
            continue
        minutes, tens, ones = digits
        if glyph(cell,29):
            if digit(glyph(cell,29)) not in (1,2):
                continue
            minutes += 10*digit(glyph(cell,29))
        seconds = minutes*60+tens*10+ones
        if not 0 < seconds <= (1200 if name == 'baron' else 900):
            continue
        result[name] = seconds
    dragon = rgb.crop((96,58,192,87))
    centered = classify(descriptor(dragon,50), icons)
    left = classify(descriptor(dragon,20), icons)
    if centered and not left and 'dragon' not in result:
        result.update(kind=centered, centered=True)
    elif left and not centered:
        result['kind'] = left
    return result


def search_region(width, height):
    return max(0, width-round(height*.32)), round(height*.25), width, round(height*.91)


def locate_timer(image):
    """Find the gold dragon cell and verify blue/red buff neighbours."""
    width, height = image.size
    px = image.load()

    def gold(rgb):
        r,g,b = rgb
        return r > 105 and 55 < g < 155 and r > g+22 and g > b+40

    for right in range(width, int(width*.65), -8):
        x = right-6
        start = None
        for y in range(height):
            if gold(px[x,y]):
                if start is None:
                    start = y
                continue
            if start is None:
                continue
            h = y-start
            cy = (y+start)//2
            start = None
            if not 11 <= h <= height*.12 or cy < 3*h or cy+h >= height:
                continue
            r,g,b = px[x,cy-h]
            if b < r+35:
                continue
            r,g,b = px[x,cy+h]
            if r < b+45:
                continue
            end = x
            while end < width and gold(px[end,cy]):
                end += 1
            # Tile border around the two columns, sampled above the icon.
            # Scan from the baron side so text and the icon do not truncate the width.
            left = max(0,end-round(4.1*h))
            for xx in range(left,end-round(2.65*h)):
                if sum(gold(px[xx,j]) for j in range(y-h+1,y-1,2)) >= h*.3:
                    left = xx
                    break
            else:
                continue
            w = end-left
            if end-2*w < 0:
                continue
            row = w*29/96
            top = round(cy-2.5*row)
            bottom = top+round(4*row)
            if 0 <= top and bottom <= height:
                return end-2*w,top,end,bottom
    return None


def select_strip(image, fallback, icons=ICONS):
    found = locate_timer(image)
    candidates = [fallback]
    if found:
        candidates += [found, (found[0]+2,found[1]+1,found[2],found[3])]
    best = None
    for box in candidates:
        strip = image.crop(box)
        readings = read_strip(strip, icons)
        score = sum(key in readings for key in SLOTS) + 2*('kind' in readings)
        if best is None or score > best[0]:
            best = score,strip,readings,box
    return (*best[1:], found)


def fit_minimap(http, generation, width, height, origin, box, found, readings):
    """Use the first OCR-confirmed panel as a ruler for the square minimap."""
    if getattr(http, 'minimap', (None,))[0] == generation:
        return
    if not found or sum(k in readings for k in SLOTS) < 2:
        return
    if max(abs(a-b) for a,b in zip(box,found)) > 4:
        return
    left, _, right, base = found
    # Reference HUD at 2048x1152 has a 14 px gap below the timer.
    bottom = height - origin[1] - base - 14*(right-left)/192
    if not (.14*height <= bottom <= .54*height and
            0 <= width-origin[0]-right <= .04*height):
        return
    size = bottom/286
    http.minimap = generation, dict(width=283*size/width, height=136*size/height,
                                    bottom=bottom/height)
    print('[Hanbit HUD] minimap fit', http.minimap, flush=True)


def stable(previous, current):
    out = {key: current[key] for key in SLOTS if key in current and key in previous
           and 0 <= previous[key]-current[key] <= 2}
    if (('dragon' in out or current.get('centered'))
            and current.get('kind') and current['kind'] == previous.get('kind')
            and current.get('centered') == previous.get('centered')):
        if current.get('centered'):
            out['centered'] = True
        out['kind'] = current['kind']
    return out


def pit_phase(strip, readings):
    # Keep the active slot while its purple tile remains but digits are absent.
    rgb = strip.resize((192, 116))
    for slot in ('grubs', 'herald'):
        x = SLOTS[slot][0]
        colors = [rgb.getpixel((x+i, j)) for i in (4, 33, 90) for j in (5, 14, 23)]
        if slot in readings or sum(r > g+22 and b > g+42 and b > r
                                    for r,g,b in colors) >= 7:
            return slot
    return 'baron' if 'baron' in readings else None


class PitTracker:
    def __init__(self):
        self.phase = self.candidate = self.clock = None
        self.count = 0

    def update(self, phase, clock):
        if self.clock is not None and not 0 <= clock-self.clock <= 2:
            self.__init__()
        self.clock = clock
        self.count = self.count+1 if phase == self.candidate else 1
        self.candidate = phase
        if self.count >= (3 if self.phase else 2):
            self.phase = phase
        return self.phase


def confirm(previous, current, prior_kind):
    values = stable(previous, current)
    if values.get('kind') != prior_kind:
        values.pop('kind', None)
        values.pop('centered', None)
    return values


# Binary stroke features for 드래곤을 and 바람 in the Korean announcement.
DRAGON_WORD = 0x1202fc007c0ff81f1207ff01c31800011200030300100001120003010110000112004200ff10000112004200001000101e004000001ff81012004007ff000010121fffc000000010120000000000001f920000000100000012040000007ffe0012040001ff00000012040000000000001203fe01ef0000000000000000
AIR_WORD = 0x8000620881fc6218800462188004621881fc73f881006208f1006208818f620880002208800003f8807fc000804040008040000080400000807fc00000000


def banner_region(width, height):
    scale = height / 1152
    return (round(width/2-352*scale), round(220*scale),
            round(width/2+352*scale), round(300*scale))


def word_mask(image, left, width, y):
    text = image.crop((left,y,left+width,y+16))
    return int.from_bytes(text.point(lambda v: 255 if v >= 132 else 0, mode='1').tobytes(), 'big')


def match_word(image, ref, width, positions):
    best = (0, 0)
    for x in positions:
        for y in (9,8,10):
            bits = word_mask(image,x,width,y)
            score = (bits & ref).bit_count() / (bits | ref).bit_count()
            best = max(best, (score,x))
    return best


def read_announcement(image):
    """Korean dragon text plus the team-coloured underline, no chat or scoreboard."""
    panel = image.convert('RGB').resize((352,40))
    blue = red = 0
    for x in range(150,203,3):
        colors = [panel.getpixel((x,y)) for y in range(30,35)]
        blue += any(b-r > 85 and b > 135 and g > r+30 for r,g,b in colors)
        red += any(r-b > 85 and r > 135 and r-g > 55 for r,g,b in colors)
    if max(blue,red) < 12 or min(blue,red) > 3:
        return None, None
    gray = panel.convert('L')
    score,x = match_word(gray, DRAGON_WORD, 64, range(124,190))
    if score < .45:
        return None, int(red > blue)
    air,_ = match_word(gray, AIR_WORD, 32, range(x-59,x-54))
    return (int(red > blue), 'Air' if air >= .48 else None), None


def read_banner(image):
    return read_announcement(image)[0]


class BaronTracker:
    """Pair a new confirmed pit countdown with a recent non-dragon team banner."""
    def __init__(self):
        self.last = self.previous = self.recent = self.event = None
        self.high = -1

    def sample(self, values, clock, blocked, side):
        if blocked or (self.last is not None and not 0 <= clock-self.last <= 3):
            self.previous = self.recent = self.event = None
        self.last = clock
        if blocked or clock < 1200:
            return None
        if side is not None and side == self.previous:
            self.recent = (clock,side)
        self.previous = side
        left = values.get('baron') or 0
        at = clock+left-360
        if (values.get('pit')=='baron' and 355<=left<=360 and at>=1200
                and at>self.high+10):
            self.high = at
            self.event = dict(at=at,kind='바론',side=None,killer='',victim='',left='',right='')
        if self.event and 0<=clock-self.event['at']<5:
            if self.recent and clock-self.recent[0]<=4 and self.recent[0]>=self.event['at']-1:
                if self.event['side'] is None:
                    self.event = dict(self.event,side=self.recent[1])
            return self.event


class DrakeTracker:
    """Combine timer and banner evidence on the same game timeline."""
    def __init__(self):
        self.first_done = False
        self.high = -1
        self.history = []
        self.reset()

    def reset(self):
        self.last = self.ready = self.event = self.banner = self.recent_banner = None

    def elder_buff(self, clock):
        for event in reversed(self.history):
            if event['element'] == 'Elder' and 0 <= clock-event['at'] < 150:
                return dict(side=event['side'], at=event['at'])

    def stacks(self, clock):
        teams = [[], []]
        for event in self.history:
            if event['at'] <= clock and event['element'] in KINDS and event['element'] != 'Elder':
                side = event['side']
                if len(teams[side]) < 4:
                    teams[side].append(event['element'])
        return teams

    def sample(self, values, clock, replay=False, banner=None, first=None, api_rows=()):
        if replay:
            self.reset()
            return None
        if self.last is not None and not 0 <= clock-self.last <= 2:
            self.reset()
        self.last = clock
        left = values.get('dragon') or 0
        if banner:
            self.recent_banner = (clock,banner)
        if self.first_done:
            first = None
        if first and not self.history and clock >= 300 and 0 < left <= 300:
            # A confirmed countdown after first spawn is the NEXT dragon.
            self.first_done = True
            if left >= 295:
                self.ready = (clock, first)
        if values.get('centered') and values.get('kind') in KINDS:
            self.ready = (clock, values['kind'])
        elif self.ready and clock-self.ready[0] > 5:
            self.ready = None
        elif self.ready and values.get('dragon'):
            # The new icon is the NEXT spawn. Keep the old icon for the kill.
            _, element = self.ready
            self.ready = None
            left = values['dragon']
            if (clock >= 300 and clock > self.high + 10
                    and (295 <= left <= 300 or 355 <= left <= 360)):
                self.high = clock
                self.event = dict(at=clock, side=None, element=element,
                                  kind='장로' if element == 'Elder' else '용',
                                  killer='', victim='', left='', right='')
        # A fresh respawn plus a team banner are independent observations.
        pending = self.event and self.event['side'] is None and 0 <= clock-self.event['at'] < 5
        # The banner can disappear before two confirmed timer samples arrive.
        evidence = banner
        # A confirmed respawn clock may arrive after the short banner.
        paired = (self.recent_banner and 292 <= left <= 300
                  and abs(clock+left-300-self.recent_banner[0]) <= 2)
        if self.recent_banner and 0 <= clock-self.recent_banner[0] <= (8 if paired else 4):
            recent = self.recent_banner[1]
            # One short, dragon-specific banner can identify an unowned API kill.
            match = next((row for row in reversed(api_rows)
                          if row.get('side') is None and 0 <= clock-row['at'] <= 5
                          and abs(self.recent_banner[0]-row['at']) <= 4
                          and row['at'] > self.high+10), None)
            if match and not pending:
                self.event = dict(at=match['at'],side=None,
                                  element=match.get('element') or recent[1])
                pending = True
            if pending:
                evidence = recent
            elif (clock>=300 and (295<=left<=300 or paired) and clock>self.high+10
                  and not self.ready and not (self.event and clock-self.event['at']<5)):
                self.event=dict(at=clock,side=None,element=first or recent[1])
                pending=True
                evidence=recent
        if evidence and (pending or banner == self.banner) and clock >= self.high:
            if pending or clock > self.high + 10:
                side, name = evidence
                element = (first if not self.history else None) or (
                    self.event['element'] if pending else (self.ready[1] if self.ready else name))
                self.high = clock
                self.event = dict(at=self.event['at'] if pending else clock,
                                  side=side, element=element,
                                  kind='장로' if element == 'Elder' else '용',
                                  killer='',victim='',left='',right='')
                self.first_done = True
                self.history.append(self.event)
                self.ready = None
        self.banner = banner
        if self.event and 0 <= clock-self.event['at'] < 5:
            return self.event
        return None


def game_window(win):
    foreground = win.GetForegroundWindow()
    hwnd = (win.FindWindowW('RiotWindowClass', None)
            or win.FindWindowW(None, 'League of Legends (TM) Client'))
    if not hwnd or not win.IsWindowVisible(hwnd) or win.IsIconic(hwnd):
        return None, False
    return hwnd, hwnd != foreground


class WindowFeed:
    combat_enabled = False
    """Window-specific capture only. Do not use desktop pixels behind other apps."""
    def __init__(self):
        self.control = self.target = self.latest = None
        self.token = 0
        self.retry = 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self.token += 1
        control = self.control
        self.control = self.target = self.latest = None
        if control:
            try:
                control.stop()
            except Exception as exc:
                print('[Hanbit HUD] stop:', type(exc).__name__, flush=True)

    def open(self, hwnd, w, h):
        from windows_capture import WindowsCapture
        from PIL import Image
        token = self.token
        capture = WindowsCapture(window_hwnd=hwnd, cursor_capture=False,
                                 minimum_update_interval=250)
        last = -1

        @capture.event
        def on_frame_arrived(frame, capture_control):
            nonlocal last
            now = time.monotonic()
            if self.token != token or now-last < .20:
                return
            last = now
            # Borderless frames match client size. For decorated windows
            # account for side borders and the title bar above the client.
            dx = (frame.width-w)//2
            dy = frame.height-h-dx
            if not (0 <= dx <= 40 and 0 <= dy <= 120):
                return

            def extract(bounds):
                x,y,r,b = bounds
                data = frame.frame_buffer[y+dy:b+dy,x+dx:r+dx]
                return Image.frombytes('RGB',(r-x,b-y),data.tobytes(),'raw','BGRX')
            area = extract(search_region(w,h))
            banner = extract(banner_region(w,h))
            field = extract(combat.region(w,h)) if self.combat_enabled else None
            if token == self.token:
                self.latest = (now,area,banner,field)

        @capture.event
        def on_closed():
            if token == self.token:
                self.latest = None

        self.control = capture.start_free_threaded()
        self.target = (hwnd,w,h)
        self.started = time.monotonic()
        print('[Hanbit HUD] background capture started', flush=True)

    def take(self, hwnd, w, h):
        now = time.monotonic()
        if self.target != (hwnd,w,h):
            if now < self.retry:
                return None
            self.close()
            try:
                self.open(hwnd,w,h)
            except Exception as exc:
                self.close()
                self.retry = now+10
                print('[Hanbit HUD] background unavailable:',exc,flush=True)
            return None
        sample, self.latest = self.latest, None
        if sample and now-sample[0] < .85:
            self.started = now
            return sample[1:]
        if now-self.started > 4:
            self.close()
            self.retry = now+2
            print('[Hanbit HUD] background frames stopped', flush=True)
        return None


def watch(server):
    # Read only a small part of the foreground League window, never save frames.
    import ctypes
    from ctypes import wintypes
    import mss
    from PIL import Image
    win = ctypes.WinDLL('user32')
    win.GetForegroundWindow.restype = wintypes.HWND
    win.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    win.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    win.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    win.FindWindowW.restype = wintypes.HWND
    win.IsWindowVisible.argtypes = win.IsIconic.argtypes = [wintypes.HWND]
    if hasattr(win, 'SetThreadDpiAwarenessContext'):
        win.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    icons = dict(ICONS)
    for key in KINDS:
        from graphics_config import ROOT
        path = ROOT/'local'/(key+'.png')
        if path.exists():
            with Image.open(path) as ref:
                cell = ref.crop(region(*ref.size)).convert('RGB').resize((192,116)).crop((96,58,192,87))
                options = [descriptor(cell,x) for x in (20,50)]
                icons[key] = max(options, key=lambda item: max(item[0])-min(item[0]))
    previous = {}
    prior_kind = None
    tracker = PitTracker()
    reported = status = None
    drakes = DrakeTracker(); barons = BaronTracker()
    from objective_clock import ObjectiveClock
    anchor = ObjectiveClock()
    generation = None
    with mss.mss() as screen, WindowFeed() as feed:
        print('[Hanbit HUD] capture ready', flush=True)
        server.vision_status = '롤 화면 대기'
        while not server.stop.wait(.33):
            hwnd, background = game_window(win)
            rect, origin = wintypes.RECT(), wintypes.POINT()
            snap = server.state.snapshot(include_hud=True)
            if snap['generation'] != generation:
                drakes = DrakeTracker(); barons = BaronTracker()
                previous, prior_kind = {}, None
                anchor = ObjectiveClock()
                tracker = PitTracker()
                fight = combat.FightTracker()
                generation = snap['generation']
            game = bool(hwnd)
            if not background:
                feed.close()
            if (not game or not snap['fresh'] or snap['hidden'] or snap['mode'] != 'auto'
                    or not win.GetClientRect(hwnd,ctypes.byref(rect))
                    or not win.ClientToScreen(hwnd,ctypes.byref(origin))):
                feed.close()
                prior_kind = None
                previous = {}
                tracker = PitTracker()
                drakes.reset()
                server.vision_status = "롤 화면 대기" if not game else "자동 점수 대기"
                if status != server.vision_status:
                    status = server.vision_status
                    print('[Hanbit HUD]', status, flush=True)
                server.http.vision = None
                continue
            x,y,r,b = search_region(rect.right,rect.bottom)
            if x < 0 or r-x < 100:
                continue
            if background:
                feed.combat_enabled=server.http.compare.auto
                sample = feed.take(hwnd,rect.right,rect.bottom)
                if not sample:
                    server.vision_status = '백그라운드 프레임 대기'
                    continue
                area, message, field = sample
            else:
                if win.GetForegroundWindow() != hwnd:
                    continue
                frame = screen.grab((origin.x+x,origin.y+y,origin.x+r,origin.y+b))
                area = Image.frombytes('RGB',frame.size,frame.rgb)
                field=None
                if server.http.compare.auto:
                    l,t,right,bottom=combat.region(rect.right,rect.bottom)
                    crop=screen.grab((origin.x+l,origin.y+t,origin.x+right,origin.y+bottom))
                    field=Image.frombytes('RGB',crop.size,crop.rgb)
            timeline = server.timeline.snapshot()
            clock = snap['frame']['clock']
            blocked = timeline['replay'] or bool(timeline['cue'])
            if anchor.last is not None and not 0 <= clock-anchor.last <= 3:
                previous, prior_kind, tracker = {}, None, PitTracker()
                fight = combat.FightTracker()
            anchor.advance(clock, blocked)
            if blocked:
                fight = combat.FightTracker()
                previous, prior_kind, tracker = {}, None, PitTracker()
                drakes.reset()
                server.http.vision = None
                continue
            if field is not None and server.http.compare.auto:
                server.http.compare.observe(generation,fight.update(field,time.monotonic()))
            else:
                fight = combat.FightTracker()
            if anchor.skip(clock):
                current = {}
                previous, prior_kind = {}, None
                values = anchor.render(clock, {})
            else:
                a,c,d,e = region(rect.right,rect.bottom)
                strip,current,box,found = select_strip(area,(a-x,c-y,d-x,e-y),icons)
                fit_minimap(server.http, generation, rect.right, rect.bottom,
                            (x,y), box, found, current)
                state = (rect.right,rect.bottom,box,bool(current))
                if state != status:
                    status = state
                    print('[Hanbit HUD] client',rect.right,rect.bottom,'timer',box,'read',current,flush=True)
                phase = tracker.update(pit_phase(strip, current), snap['frame']['clock'])
                values = confirm(previous, current, prior_kind)
                prior_kind = previous.get('kind')
                if phase:
                    values["pit"] = phase
                values = anchor.sample(clock, values)
            banner = other_side = None
            if background and not blocked:
                banner, other_side = read_announcement(message)
            elif not blocked and win.GetForegroundWindow() == hwnd:
                x,y,r,b = banner_region(rect.right,rect.bottom)
                notice = screen.grab((origin.x+x,origin.y+y,origin.x+r,origin.y+b))
                banner, other_side = read_announcement(Image.frombytes('RGB',notice.size,notice.rgb))
            selected_gen, first = server.http.first_drake
            known = (snap.get('hud') or {}).get('dragons') or []
            if any(known):
                drakes.first_done = True
            credit = server.http.first_credit
            if credit and credit[0] == generation and not drakes.history and not any(known):
                _, at, side, element = credit
                drakes.history.append(dict(at=at,side=side,element=element))
                drakes.first_done = True
                drakes.high = at
                drakes.event = drakes.ready = None
            if selected_gen != generation or drakes.first_done:
                first = None
            api_rows = (snap.get('hud') or {}).get('drakeRows', [])
            event = drakes.sample(values, clock, blocked, banner, first, api_rows)
            baron = barons.sample(values,clock,blocked,other_side)
            if baron:
                values['baronEvent'] = baron
                if baron['side'] is not None:
                    values['baronBuff'] = dict(side=baron['side'],at=baron['at'])
            if drakes.first_done:
                values['firstDone'] = True
            buff = drakes.elder_buff(clock)
            if buff:
                values['elderBuff'] = buff
            values['drakeRows'] = [dict(at=e['at'],side=e['side'],element=e['element'])
                                   for e in drakes.history if e['at']<=clock and e['element']!='Elder']
            stacks = drakes.stacks(clock)
            if any(stacks):
                values['seenDragons'] = stacks
            if event:
                values['drakeEvent'] = event
            previous = current
            server.http.vision = (time.monotonic(), snap['frame']['clock'], values, snap['generation'])
            server.vision_status = '숫자 확인 중'
            if values.get('dragon'):
                server.vision_status = '용 %d:%02d' % divmod(values['dragon'], 60)
            elif values.get('centered'):
                server.vision_status = '용 아이콘 감지'
            if background:
                server.vision_status = '백그라운드 · ' + server.vision_status
            if values and values != reported:
                reported = values
                print('[Hanbit HUD]',values,flush=True)


def start(server):
    import threading
    server.vision_status = '캡처 준비 중'
    def run():
        try:
            watch(server)
        except ImportError as exc:
            server.vision_status = '설치 필요 · StartVision.cmd 실행'
            print('[Hanbit HUD]', exc, 'Run: py -m pip install -r requirements-vision.txt', flush=True)
        except Exception as exc:
            server.vision_status = '캡처 중단 · CMD 확인'
            print('[Hanbit HUD] capture stopped:',type(exc).__name__,str(exc))
    threading.Thread(target=run,daemon=True).start()


if __name__ == '__main__':
    from PIL import Image
    import sys
    with Image.open(sys.argv[1]) as image:
        l,t,r,b = search_region(*image.size)
        x,y,w,h = region(*image.size)
        print(select_strip(image.convert('RGB').crop((l,t,r,b)),(x-l,y-t,w-l,h-t))[1])
