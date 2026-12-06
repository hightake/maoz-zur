"""Builds the full "Maoz Tzur" video: opening, photos, singing with lyrics page, montage, closing.

usage:
  python3 compose.py BUILD_DIR OUT.mp4                 # full render
  python3 compose.py BUILD_DIR --stills 10,70.5,300    # PNG stills at given timeline seconds
BUILD_DIR must contain v1.mp4, v2.mp4, paper.png, lyrics/*.png, slides/*.png
"""
import json, math, os, subprocess, sys
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
B = sys.argv[1]
FPS = 30000 / 1001
W, H = 1920, 1080
L = 45.045                       # length of each of the user's split files (1000.., 2000..)

# ---------- layout ----------
SLOT = (40, 153, 1376, 774)      # video: full width of the footage, ~3/4 of the screen
PANEL_X = 1440                   # lyrics page (480 wide) on the right

# ---------- timeline (seconds) ----------
T_TITLE, T_THANKS = 0.0, 9.0
PHOTOS = [  # name, focal x/y, zoom end
    ('zeidi_seated.jpg', .70, .33, 1.10),
    ('zeidi_closeup.jpg', .50, .33, 1.08),
    ('zeidi_lighting.jpg', .62, .28, 1.08),
    ('bobbe_menorah.jpg', .50, .35, 1.06),
]
T_PHOTOS, PHOTO_DUR, STEP = 16.0, 7.0, 6.5
T_CARD = T_PHOTOS + STEP * len(PHOTOS)          # 42.0
CARD_DUR = 14.5
T_PLACE = T_CARD + CARD_DUR - 0.5               # 56.0  reserved: menorah before/after
T_V1 = T_PLACE + 5.0                            # 61.0
V1_VIS_END = 9 * L                              # music ends where file 1009 starts
V1_AUD_END = 9 * L + 2.5                        # second half of 1009 removed
T_MONT = T_V1 + V1_VIS_END - 0.5
MONTAGE = [('bobbe_menorah.jpg', .5, .35, 1.05), ('zeidi_seated.jpg', .7, .33, 1.06), ('zeidi_lighting.jpg', .62, .28, 1.06)]
MONT_STEP = 3.4
T_V2 = T_MONT + MONT_STEP * len(MONTAGE)
V2_LEN = 266.5
HALF_FROM = 5 * L                               # file 2005: right half only (son at keyboard)
ZEIDI_FADE = (V2_LEN - 8.0, V2_LEN - 2.0)       # once: footage melts into Zeidi
T_CLOSE = T_V2 + V2_LEN - 1.0
CLOSE_DUR = 12.0
TOTAL = T_CLOSE + CLOSE_DUR

def cue(f, s): return f * L + s
LEAD = 0.25
V1_CUES = [(0, -1, -9)] + [(cue(f, s) - LEAD, v, l) for f, s, v, l in [
    (0, 23, 0, 0), (0, 39, 0, 1), (1, 3, 0, 1), (1, 17, 0, 2), (1, 32, 0, 3), (2, 0, 0, 3), (2, 13, 0, 3),
    (2, 32, 1, 0), (3, 5, 1, 0), (3, 30, 1, 1), (4, 18, 1, 2), (4, 24, 1, 3), (4, 33, 1, 3),
    (4, 43, 2, 0), (5, 16, 2, 0), (5, 33, 2, 1), (6, 10, 2, 1), (6, 27, 2, 3),
    (7, 8, 3, 0), (7, 41, 3, 1), (8, 7, 3, 2), (8, 23, 3, 3), (8, 27, 3, 2), (8, 42, 3, 3), (9, 0, 3, -1)]]
V1_CUES[0] = (-99, 0, -1)
V2_CUES = [(-99, 4, -1)] + [(cue(f, s) - LEAD, v, l) for f, s, v, l in [
    (0, 6, 4, 0), (0, 20, 4, 0), (0, 30, 4, 0), (1, 1, 4, 0), (1, 11, 4, 1), (1, 18, 4, 1), (1, 26, 4, 1),
    (1, 31, 4, 1), (1, 37, 4, 0), (2, 5, 4, 0), (2, 16, 4, 1), (2, 28, 4, 1), (2, 43, 4, 1),
    (3, 12, 4, 2), (3, 27, 4, 2), (3, 33, 4, 3), (3, 40, 4, 3), (4, 21, 4, -1)]]

def dedupe(cues):
    out = []
    for c in cues:
        if not out or (c[1], c[2]) != (out[-1][1], out[-1][2]): out.append(c)
    return out
V1_CUES, V2_CUES = dedupe(V1_CUES), dedupe(V2_CUES)

# ---------- helpers ----------
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def blend(a, b, t):
    if t <= 0: return a
    if t >= 1: return b
    return cv2.addWeighted(a, 1 - t, b, t, 0)

paper = cv2.imread(os.path.join(B, 'paper.png'))
def load_overlay(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    return im[..., :3].astype(np.float32), (im[..., 3:4].astype(np.float32) / 255.)
def over(base, ov):
    rgb, a = ov
    return (base.astype(np.float32) * (1 - a) + rgb * a).astype(np.uint8)

slides = {k: load_overlay(os.path.join(B, 'slides', k + '.png')) for k in ['title', 'thanks', 'placeholder', 'closing']}
# lyrics panels pre-composited onto the paper
lyr = {}
for v in range(5):
    for l in [-1, 0, 1, 2, 3]:
        ov = load_overlay(os.path.join(B, 'lyrics', f'v{v}_{"n" if l < 0 else l}.png'))
        lyr[(v, l)] = over(paper[:, PANEL_X:PANEL_X + 480], ov)

def fit(iw, ih, bw, bh):
    s = min(bw / iw, bh / ih); return int(round(iw * s)), int(round(ih * s))

class KenBurns:
    def __init__(self, name, rect, fx, fy, z1):
        im = cv2.imread(os.path.join(HERE, 'assets/photos', name))
        self.x, self.y, self.w, self.h = rect
        self.src = cv2.resize(im, (int(self.w * z1), int(self.h * z1)), interpolation=cv2.INTER_AREA)
        self.fx, self.fy, self.z1 = fx, fy, z1
    def draw(self, canvas, p):
        z = 1 + (self.z1 - 1) * p
        Sw, Sh = self.src.shape[1], self.src.shape[0]
        ww, wh = Sw / z, Sh / z
        k = (z - 1) / (self.z1 - 1) if self.z1 > 1 else 0
        cx = clamp(Sw / 2 + (self.fx * Sw - Sw / 2) * k, ww / 2, Sw - ww / 2)
        cy = clamp(Sh / 2 + (self.fy * Sh - Sh / 2) * k, wh / 2, Sh - wh / 2)
        s = self.w / ww
        M = np.float32([[s, 0, -(cx - ww / 2) * s], [0, s, -(cy - wh / 2) * s]])
        canvas[self.y:self.y + self.h, self.x:self.x + self.w] = cv2.warpAffine(
            self.src, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def centered_rect(name, bw=1760, bh=960, cx=W // 2, cy=H // 2):
    im = cv2.imread(os.path.join(HERE, 'assets/photos', name))
    w, h = fit(im.shape[1], im.shape[0], bw, bh)
    return (cx - w // 2, cy - h // 2, w, h)

class VideoReader:
    def __init__(self, path, start_frame=0):
        self.path, self.idx, self.frame = path, start_frame - 1, None
        ss = start_frame / FPS
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{ss:.4f}', '-i', path,
                                   '-vf', f'scale={SLOT[2]}:{SLOT[3]}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                                  stdout=subprocess.PIPE)
        self.n = SLOT[2] * SLOT[3] * 3
    def get(self, i):
        while self.idx < i:
            buf = self.p.stdout.read(self.n)
            if len(buf) < self.n: break
            self.frame = np.frombuffer(buf, np.uint8).reshape(SLOT[3], SLOT[2], 3); self.idx += 1
        return self.frame

# ---------- clips ----------
class Clip:
    def __init__(self, start, dur, fade): self.start, self.end, self.fade = start, start + dur, fade
    def alpha(self, t): return 1.0 if self.fade <= 0 else smooth((t - self.start) / self.fade)

class Still(Clip):
    """paper + optional Ken Burns photo + optional text overlay"""
    def __init__(self, start, dur, fade, kb=None, overlay=None, pan=None):
        super().__init__(start, dur, fade); self.kb, self.ov, self.pan = kb, overlay, pan
    def render(self, t):
        c = paper.copy(); p = clamp((t - self.start) / (self.end - self.start))
        if self.kb: self.kb.draw(c, p)
        if self.pan: self.pan.draw(c, smooth(p))
        if self.ov: c = over(c, self.ov)
        return c

class CardPan:
    """the tall printed card, slowly read from top to bottom"""
    def __init__(self):
        im = cv2.imread(os.path.join(HERE, 'assets/photos/card_full.jpg'))
        self.w = 900; self.hh = int(im.shape[0] * self.w / im.shape[1])
        self.src = cv2.resize(im, (self.w, self.hh), interpolation=cv2.INTER_AREA)
        self.x, self.y, self.vh = (W - self.w) // 2, 40, 1000
    def draw(self, c, p):
        off = p * (self.hh - self.vh)
        M = np.float32([[1, 0, 0], [0, 1, -off]])
        c[self.y:self.y + self.vh, self.x:self.x + self.w] = cv2.warpAffine(self.src, M, (self.w, self.vh), flags=cv2.INTER_LINEAR)

class Singing(Clip):
    def __init__(self, start, vis_len, fade, path, cues, half_from=None, zeidi=None):
        super().__init__(start, vis_len, fade)
        self.path, self.cues, self.half_from, self.zeidi, self.rd = path, cues, half_from, zeidi, None
        if zeidi:
            im = cv2.imread(os.path.join(HERE, 'assets/photos/zeidi_closeup.jpg'))
            w, h = fit(im.shape[1], im.shape[0], SLOT[2], SLOT[3])
            self.zslot = paper[SLOT[1]:SLOT[1] + SLOT[3], SLOT[0]:SLOT[0] + SLOT[2]].copy()
            x0 = (SLOT[2] - w) // 2
            self.zslot[:, x0:x0 + w] = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    def lyrics(self, tau):
        i = max(k for k, c in enumerate(self.cues) if c[0] <= tau)
        cur = lyr[(self.cues[i][1], self.cues[i][2])]
        if i == 0: return cur
        prev = self.cues[i - 1]; dur = 0.6 if prev[1] != self.cues[i][1] else 0.3
        return blend(lyr[(prev[1], prev[2])], cur, smooth((tau - self.cues[i][0]) / dur))
    def render(self, t):
        tau = t - self.start
        fi = int(round(tau * FPS))
        if self.rd is None: self.rd = VideoReader(self.path, fi)
        v = self.rd.get(fi)
        x, y, w, h = SLOT
        c = paper.copy()
        slot = v
        if self.half_from is not None and tau > self.half_from:
            half = paper[y:y + h, x:x + w].copy(); half[:, w // 4:w // 4 + w // 2] = v[:, w // 2:]
            slot = blend(v, half, smooth((tau - self.half_from) / 1.0))
        if self.zeidi:
            slot = blend(slot, self.zslot, smooth((tau - self.zeidi[0]) / (self.zeidi[1] - self.zeidi[0])))
        c[y:y + h, x:x + w] = slot
        c[:, PANEL_X:PANEL_X + 480] = self.lyrics(tau)
        return c

def build():
    clips = []
    clips.append(Still(T_TITLE, T_THANKS + 1.2 - T_TITLE, 1.5,
                       kb=KenBurns('card_zeidi_menorah.jpg', (750, 162, 1130, 756), .62, .35, 1.06), overlay=slides['title']))
    clips.append(Still(T_THANKS, T_PHOTOS + 1.2 - T_THANKS, 1.2, overlay=slides['thanks']))
    for i, (n, fx, fy, z) in enumerate(PHOTOS):
        clips.append(Still(T_PHOTOS + i * STEP, PHOTO_DUR, 1.2, kb=KenBurns(n, centered_rect(n), fx, fy, z)))
    clips.append(Still(T_CARD, CARD_DUR, 1.2, pan=CardPan()))
    clips.append(Still(T_PLACE, T_V1 + 1 - T_PLACE, 1.0, overlay=slides['placeholder']))
    clips.append(Singing(T_V1, V1_VIS_END, 1.0, os.path.join(B, 'v1.mp4'), V1_CUES))
    for i, (n, fx, fy, z) in enumerate(MONTAGE):
        clips.append(Still(T_MONT + i * MONT_STEP, MONT_STEP + 1.0, 1.0, kb=KenBurns(n, centered_rect(n), fx, fy, z)))
    clips.append(Singing(T_V2, V2_LEN, 1.0, os.path.join(B, 'v2.mp4'), V2_CUES, half_from=HALF_FROM, zeidi=ZEIDI_FADE))
    zr = centered_rect('zeidi_closeup.jpg', 700, 940, cx=1480)
    clips.append(Still(T_CLOSE, CLOSE_DUR, 1.5, kb=KenBurns('zeidi_closeup.jpg', zr, .5, .33, 1.06), overlay=slides['closing']))
    clips.append(Still(TOTAL - 2.0, 2.0, 2.0))   # gentle fade to plain paper
    return clips

def frame_at(clips, t):
    out = None
    for c in clips:
        if c.start <= t < c.end:
            a = c.alpha(t)
            if out is None or a >= 1: out = c.render(t)
            elif a > 0: out = blend(out, c.render(t), a)
    return out if out is not None else paper.copy()

def audio(path):
    a1, a2 = os.path.join(B, 'v1.mp4'), os.path.join(B, 'v2.mp4')
    fc = (f'[0:a]atrim=0:{V1_AUD_END:.3f},afade=t=in:d=0.3,afade=t=out:st={V1_VIS_END - 0.5:.3f}:d={V1_AUD_END - V1_VIS_END + 0.5:.3f},'
          f'adelay={int(T_V1 * 1000)}:all=1[a];'
          f'[1:a]afade=t=in:d=0.2,afade=t=out:st={V2_LEN - 1.5:.3f}:d=1.5,adelay={int(T_V2 * 1000)}:all=1[b];'
          f'[a][b]amix=inputs=2:normalize=0,apad,atrim=0:{TOTAL:.3f}[o]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a1, '-i', a2, '-filter_complex', fc, '-map', '[o]',
                    '-ar', '48000', '-ac', '2', path], check=True)

def main():
    clips = build()
    if sys.argv[2] == '--stills':
        for s in sys.argv[3].split(','):
            t = float(s)
            for c in clips:
                if isinstance(c, Singing): c.rd = None
            cv2.imwrite(os.path.join(B, f'still_{t:07.2f}.png'), frame_at(clips, t))
        return
    out = sys.argv[2]
    wav = os.path.join(B, 'audio.wav'); audio(wav)
    n = int(math.ceil(TOTAL * FPS))
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                            '-r', '30000/1001', '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(frame_at(clips, i / FPS).tobytes())
        if i % 900 == 0: print(f'{i}/{n}', flush=True)
    enc.stdin.close(); enc.wait()
    print('done', TOTAL)

if __name__ == '__main__':
    main()
