"""Conservative on-screen proximity heuristic. No frames are retained."""
def region(w, h):
    return int(w*.13), int(h*.14), int(w*.83), int(h*.76)


def nearby(image):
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
            if side is not None and 15<=last-start<=44:
                cx=(start+last)//2
                if min(max(pixels[cx,y-2]),max(pixels[cx,y+2]))<115:
                    if any((cx-a)**2+(y-bb)**2<=95**2 for a,bb in bars[1-side]):
                        return True
                    bars[side].append((cx,y))
            side=color
            start=last=x
    return False
