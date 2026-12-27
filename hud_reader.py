"""Local spectator timer recognition. Only numeric data leaves the reader."""
import time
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


def icon(cell):
    return bits(cell.crop((8, 3, 31, 25)), max(91, cell.getpixel((89,13))+45), (14, 14))


# Normalized stroke descriptors, 8x13 per digit.
DIGITS = {
    0: (0x3c7ec6c3c3c3c3c3c3c3c67e3c,),
    1: (0xe7fe707070707070707070706,0x1e7fcc07070707070707070707,),
    2: (0x3c7e43030202060c18306040ff,0x7ee2820202060c18382060ffc0,),
    3: (0x187e420202061c06020303c77e,0x38fe820303021e06030303c27c,0x7c46020202061c06030382fe38,0x7c62020202061c02030383fe3c,),
    4: (0x2060e0e1212222242c2ff0602,0x6060c0e1236266644c6ff0600,0x60c0c1a36262646c4c6ff0204,0x60c0c1e12362666c4c6ff0600,0x60e0e1e1636264646c6ff0606,),
    5: (0x7e7f4040407e7e03030303e67e,0xfffec0c0c0fe8203030383fe78,),
    6: (0xc08103020707ec2c3c3c3e63c,),
    7: (0x7fff020206040c0c0818103020,),
    8: (0x3c7ec2c242667c46c383c3fe7c,),
    9: (0x187e43c3c3437e3e0404081030,0x3c7ec3c1c3437e1e0404081030,0x3c7ec3c3c3c3fe3e040c081030,0x7ee3c3c3c3c37e04040c181030,),
}
ICONS = {'Air': 0x40008003100c603181c60f3879e30f98784003001400c003}


def digit(mask):
    if not mask:
        return None
    ranked = sorted((min((mask ^ variant).bit_count() for variant in variants), n)
                    for n, variants in DIGITS.items())
    return ranked[0][1] if ranked[0][0] <= 22 and ranked[1][0]-ranked[0][0] >= 3 else None


def read_strip(strip, icons=ICONS):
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
        if name == 'dragon':
            mask = icon(cell)
            matches = [k for k,v in icons.items() if mask and (mask ^ v).bit_count() <= 34]
            if len(matches) == 1:
                result['kind'] = matches[0]
    return result


def stable(previous, current):
    out = {key: current[key] for key in SLOTS if key in current and key in previous
           and 0 <= previous[key]-current[key] <= 2}
    if 'dragon' in out and current.get('kind') and current['kind'] == previous.get('kind'):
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
    win.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    if hasattr(win, 'SetThreadDpiAwarenessContext'):
        win.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    icons = dict(ICONS)
    for key in KINDS:
        path = Path(__file__).parent/'local'/(key+'.png')
        if path.exists():
            with Image.open(path) as ref:
                icons[key] = icon(ref.crop(region(*ref.size)).convert('L').resize((192,116)).crop((96,58,192,87)))
    previous = {}
    tracker = PitTracker()
    reported = None
    with mss.mss() as screen:
        while not server.stop.wait(.33):
            hwnd = win.GetForegroundWindow()
            cls = ctypes.create_unicode_buffer(128)
            rect, origin = wintypes.RECT(), wintypes.POINT()
            win.GetClassNameW(hwnd,cls,128)
            snap = server.state.snapshot()
            if (cls.value != 'RiotWindowClass' or not snap['fresh'] or snap['hidden']
                    or not win.GetClientRect(hwnd,ctypes.byref(rect))
                    or not win.ClientToScreen(hwnd,ctypes.byref(origin))):
                previous = {}
                tracker = PitTracker()
                server.http.vision = None
                continue
            x,y,r,b = region(rect.right,rect.bottom)
            if x < 0 or r-x < 100:
                continue
            frame = screen.grab((origin.x+x,origin.y+y,origin.x+r,origin.y+b))
            strip = Image.frombytes('RGB',frame.size,frame.rgb)
            current = read_strip(strip, icons)
            phase = tracker.update(pit_phase(strip, current), snap['frame']['clock'])
            values = stable(previous,current)
            if phase:
                values["pit"] = phase
            previous = current
            server.http.vision = (time.monotonic(), snap['frame']['clock'], values)
            if values and values != reported:
                reported = values
                print('[Hanbit HUD]',values,flush=True)


def start(server):
    import threading
    def run():
        try:
            watch(server)
        except Exception as exc:
            print('[Hanbit HUD] capture stopped:',type(exc).__name__,str(exc))
    threading.Thread(target=run,daemon=True).start()


if __name__ == '__main__':
    from PIL import Image
    import sys
    with Image.open(sys.argv[1]) as image:
        print(read_strip(image.crop(region(*image.size))))
