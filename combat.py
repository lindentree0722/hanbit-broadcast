"""Conservative on-screen proximity heuristic. No frames are retained."""
def region(w, h):
    return int(w*.13), int(h*.14), int(w*.83), int(h*.76)


def health_bars(image):
    # Normalize a central 16:9 playfield crop. Ignore short minion bars,
    # allow small gaps between health segments, reject tall colour blocks.
    pixels = image.resize((420, 210), resample=0).load()
    bars = [[], []]
    for y in range(2,208,2):
        start = last = -10
        side = None
        for x in range(421):
            r,g,b = pixels[x,y] if x<420 else (0,0,0)
            color = (0 if b>140 and b>r+55 and b>g+15 else
                     1 if r>150 and r>g+60 and r>b+45 else None)
            if color is not None and side==color and x-last<=3:
                last=x
                continue
            if color is None and x-last<=2 and x<420:
                continue
            if side is not None and 7<=last-start<=44:
                cx=(start+last)//2
                if min(max(pixels[cx,y-2]),max(pixels[cx,y+2]))<115:
                    # Merge adjacent scan lines of a single bar.
                    if not any(abs(start-a)<=2 and y-bb<=4 for a,bb,_ in bars[side][-12:]):
                        bars[side].append((start,y,last-start+1))
            side=color
            start=last=x
    return bars


def close(bar, opponents):
    x,y,w=bar
    return any(v>=16 and (x+w/2-a-v/2)**2+(y-b)**2<=95**2
               for a,b,v in opponents)


def nearby(image):
    blue,red=health_bars(image)
    return any(bar[2]>=16 and close(bar,red) for bar in blue)


class FightTracker:
    """Track filled width from the left edge, not the moving health midpoint."""
    def __init__(self):
        self.previous=None

    def update(self, image, stamp):
        current=health_bars(image)
        prior=self.previous
        self.previous=(stamp,current)
        if not prior or not 0 < stamp-prior[0] <= .95:
            return False
        for side,team in enumerate(current):
            old=prior[1][side]
            for bar in team:
                x,y,width=bar
                if not close(bar,current[1-side]):
                    continue
                candidates=sorted(((x-a)**2+(y-b)**2,w) for a,b,w in old
                                  if (x-a)**2+(y-b)**2<=20**2)
                if not candidates or (len(candidates)>1 and candidates[1][0]-candidates[0][0]<36):
                    continue
                before=candidates[0][1]
                if before>=16 and before-width>=max(3,before*.10):
                    return True
        return False
