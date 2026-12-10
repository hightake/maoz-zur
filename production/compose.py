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
T_PHOTOS = 16.0
PRINTS = [  # name, appears at, centre x/y, height, angle, focal x/y, zoom, zoom_out, entry drift x/y
    ('zeidi_seated.jpg',   16.0,  860, 540, 820, -2.0, .00, .85, 1.15, False,  60, 20),   # whole photo, drifting toward the menorah (left edge is never cropped)
    ('zeidi_closeup.jpg',  21.8, 1300, 525, 900,  2.0, .50, .33, 1.12, True,  -50, 25),
    ('zeidi_lighting.jpg', 27.6,  640, 540, 900, -1.4, .62, .28, 1.10, False,  55, -20),
    ('bobbe_menorah.jpg',  33.4, 1180, 555, 720,  1.6, .50, .38, 1.08, True,  -55, 20),
]
T_CARD = 42.0
CARD_DUR = 14.5
T_PLACE = T_CARD + CARD_DUR - 0.5               # 56.0  reserved: menorah before/after
TODAY = [  # "in our time" - Zeidi's son lighting the renewed menorah, Chanukah 5787
    ('03-blessings-b.jpg',     T_PLACE + 0.6,  400, 450, 700, -3.0, .35, .45, 1.08, False,  50, 20),
    ('01-menorah-lit.jpg',     T_PLACE + 3.8,  900, 455, 700,  2.4, .5, .35, 1.08, True,  -50, 20),
    ('06-lighting.jpg',        T_PLACE + 7.0,  650, 440, 720, -0.8, .45, .40, 1.10, False,   0, 40),
]
BLESS_LEN = 66.84                               # today's blessings + lighting (son of Zeidi), own sound
T_BLESS = T_PLACE + 11.0
BLEND_IN = 1.6                                  # blessings -> plain paper -> the song fades in (no muddy overlap)
T_V1 = T_BLESS + BLESS_LEN - 0.2
V1_VIS_END = 9 * L                              # music ends where file 1009 starts
V2_OFF = 4.5                                    # v2 opens with a few silent seconds - skip them
XFADE = 0.6                                     # part 1 -> part 2: direct continuation
T_V2 = T_V1 + V1_VIS_END - XFADE
V2_LEN = 266.5
OPEN_MUSIC_VOL = 0.32                           # the family's own melody, quietly, under the opening
HALF_FROM = 5 * L                               # file 2005: right half only (son at keyboard)
ZEIDI_FADE = (V2_LEN - 8.0, V2_LEN - 2.0)       # once: footage melts into Zeidi
T_CLOSE = T_V2 + V2_LEN - V2_OFF - 1.0
CLOSE_DUR = 12.0
TOTAL = T_CLOSE + CLOSE_DUR

def cue(f, s): return f * L + s
LEAD = 0.25
V1_CUES = [(0, -1, -9)] + [(cue(f, s) - LEAD, v, l) for f, s, v, l in [
    (0, 23, 0, 0), (0, 39, 0, 1), (1, 3, 0, 1), (1, 17, 0, 2), (1, 32, 0, 3), (2, 0, 0, 3), (2, 13, 0, 3),
    (2, 32, 1, 0), (3, 5, 1, 0), (3, 30, 1, 1), (4, 18, 1, 2), (4, 24, 1, 3), (4, 33, 1, 3),
    (4, 43, 2, 0), (5, 16, 2, 0), (5, 33, 2, 1), (6, 10, 2, 1), (6, 27, 2, 2),
    (7, 8, 3, 0), (7, 41, 3, 1), (8, 7, 3, 2), (0, 376, 3, 3), (0, 386, 3, 2), (0, 393, 3, 3)]]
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
        f = os.path.join(B, 'lyrics', f'v{v}_{"n" if l < 0 else l}.png')
        if os.path.exists(f): lyr[(v, l)] = over(paper[:, PANEL_X:PANEL_X + 480], load_overlay(f))

def fit(iw, ih, bw, bh):
    s = min(bw / iw, bh / ih); return int(round(iw * s)), int(round(ih * s))

class KenBurns:
    """slow zoom toward (fx, fy); zoom_out=True runs the same move backwards"""
    def __init__(self, name, rect, fx, fy, z1, zoom_out=False):
        im = cv2.imread(os.path.join(HERE, 'assets/photos', name))
        self.x, self.y, self.w, self.h = rect
        self.src = cv2.resize(im, (int(self.w * z1), int(self.h * z1)), interpolation=cv2.INTER_AREA)
        self.fx, self.fy, self.z1, self.out = fx, fy, z1, zoom_out
    def draw(self, canvas, p):
        canvas[self.y:self.y + self.h, self.x:self.x + self.w] = self.render(p)
    def render(self, p):
        if self.out: p = 1 - p
        z = 1 + (self.z1 - 1) * p
        Sw, Sh = self.src.shape[1], self.src.shape[0]
        ww, wh = Sw / z, Sh / z
        k = (z - 1) / (self.z1 - 1) if self.z1 > 1 else 0
        cx = clamp(Sw / 2 + (self.fx * Sw - Sw / 2) * k, ww / 2, Sw - ww / 2)
        cy = clamp(Sh / 2 + (self.fy * Sh - Sh / 2) * k, wh / 2, Sh - wh / 2)
        s = self.w / ww
        M = np.float32([[s, 0, -(cx - ww / 2) * s], [0, s, -(cy - wh / 2) * s]])
        return cv2.warpAffine(self.src, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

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

class Pile(Clip):
    """photos laid one after another on the paper like prints from an album, each slightly
    turned, settling into place while it slowly zooms; older prints stay underneath a while"""
    def __init__(self, start, dur, fade, prints, keep=False):
        super().__init__(start, dur, fade)
        self.p = []
        for i, (name, t0, cx, cy, h, ang, fx, fy, z, out, dx, dy) in enumerate(prints):
            im = cv2.imread(os.path.join(HERE, 'assets/photos', name))
            w = int(round(im.shape[1] * h / im.shape[0]))
            kb = KenBurns(name, (0, 0, w, h), fx, fy, z, zoom_out=out)
            t1 = prints[i + 2][1] + 0.3 if i + 2 < len(prints) and not keep else 1e9
            self.p.append(dict(kb=kb, t0=t0, t1=t1, cx=cx, cy=cy, ang=ang, dx=dx, dy=dy, b=int(h * .035), w=w, h=h))
    def render(self, t):
        c = paper.astype(np.float32)
        for q in self.p:
            if t < q['t0'] or t > q['t1'] + 1.2: continue
            e = smooth((t - q['t0']) / 1.6)                       # entrance
            a = e * (1 - smooth((t - q['t1']) / 1.2))             # exit
            life = clamp((t - q['t0']) / 11.0)
            ph = q['kb'].render(smooth(life))
            b = q['b']; pr = np.full((q['h'] + 2 * b, q['w'] + 2 * b, 3), (236, 243, 247), np.uint8)
            pr[b:b + q['h'], b:b + q['w']] = ph
            s = 1.045 - 0.045 * e
            ang = q['ang'] + (1 - e) * 1.2
            px, py = q['cx'] + q['dx'] * (1 - e), q['cy'] + q['dy'] * (1 - e)
            M = cv2.getRotationMatrix2D((pr.shape[1] / 2, pr.shape[0] / 2), ang, s)
            M[0, 2] += px - pr.shape[1] / 2; M[1, 2] += py - pr.shape[0] / 2
            mask = cv2.warpAffine(np.full(pr.shape[:2], 255, np.uint8), M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
            img = cv2.warpAffine(pr, M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32)
            sh = cv2.GaussianBlur(np.roll(mask, (7, 5), (0, 1)), (0, 0), 9) * 0.22 * a
            c *= (1 - sh[..., None])
            m = (mask * a)[..., None]
            c = c * (1 - m) + img * m
        return np.clip(c, 0, 255).astype(np.uint8)

class TitlePile(Pile):
    """the opening: Zeidi's photo as a mounted print, the title beside it"""
    def __init__(self, start, dur, fade, prints, ov, keep=False):
        super().__init__(start, dur, fade, prints, keep); self.ov = ov
    def render(self, t): return over(super().render(t), self.ov)

class Bless(Clip):
    """the video of today's blessings, mounted like a print, with the 'in our time' text beside it"""
    VW, VH, BD = 1040, 585, 22
    def __init__(self, start, dur, fade, path, ov):
        super().__init__(start, dur, fade); self.path, self.ov, self.p, self.idx, self.frame = path, ov, None, -1, None
        w, h = self.VW + 2 * self.BD, self.VH + 2 * self.BD
        self.x, self.y = 640 - w // 2, 450 - h // 2
        bg = paper.astype(np.float32)
        m = np.zeros((H, W), np.float32); m[self.y:self.y + h, self.x:self.x + w] = 1
        sh = cv2.GaussianBlur(np.roll(m, (7, 5), (0, 1)), (0, 0), 9) * 0.22
        bg *= (1 - sh[..., None]); bg[self.y:self.y + h, self.x:self.x + w] = (236, 243, 247)
        self.base = over(bg.astype(np.uint8), ov)
    def render(self, t):
        fi = int(round((t - self.start) * FPS))
        if self.p is None:
            self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{fi / FPS:.3f}', '-i', self.path, '-vf',
                                       f'fps=30000/1001,scale={self.VW}:{self.VH}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                                      stdout=subprocess.PIPE); self.idx = fi - 1
        n = self.VW * self.VH * 3
        while self.idx < fi:
            buf = self.p.stdout.read(n)
            if len(buf) < n: break
            self.frame = np.frombuffer(buf, np.uint8).reshape(self.VH, self.VW, 3); self.idx += 1
        c = self.base.copy()
        if self.frame is not None:
            x, y = self.x + self.BD, self.y + self.BD
            c[y:y + self.VH, x:x + self.VW] = self.frame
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
    def __init__(self, start, vis_len, fade, path, cues, half_from=None, zeidi=None, src_off=0.0):
        super().__init__(start, vis_len, fade)
        self.path, self.cues, self.half_from, self.zeidi, self.rd = path, cues, half_from, zeidi, None
        self.off = src_off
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
        tau = t - self.start + self.off          # time in the source recording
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
    clips.append(TitlePile(T_TITLE, T_THANKS + 1.2 - T_TITLE, 1.5,
                           [('card_zeidi_menorah.jpg', T_TITLE, 1310, 540, 700, -1.6, .62, .35, 1.06, False, -40, 10)], slides['title']))
    clips.append(Still(T_THANKS, T_PHOTOS + 1.2 - T_THANKS, 1.2, overlay=slides['thanks']))
    clips.append(Pile(T_PHOTOS, T_CARD + 1.5 - T_PHOTOS, 1.2, PRINTS))
    clips.append(Still(T_CARD, CARD_DUR, 1.2, pan=CardPan()))
    clips.append(TitlePile(T_PLACE, T_BLESS + 1.5 - T_PLACE, 1.0, TODAY, slides['placeholder'], keep=True))
    clips.append(Bless(T_BLESS, BLESS_LEN, 1.2, os.path.join(B, 'bless.mp4'), slides['placeholder']))
    clips.append(Still(T_BLESS + BLESS_LEN - 1.4, 1.4, 1.2))   # a breath of plain paper
    clips.append(Singing(T_V1, V1_VIS_END, BLEND_IN, os.path.join(B, 'v1.mp4'), V1_CUES))
    clips.append(Singing(T_V2, V2_LEN - V2_OFF, XFADE, os.path.join(B, 'v2.mp4'), V2_CUES,
                         half_from=HALF_FROM, zeidi=ZEIDI_FADE, src_off=V2_OFF))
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
    om = T_BLESS + 1.0  # quiet melody under the opening (the family's own singing, part 2)
    fc = (          f'[2:a]atrim={V2_OFF}:{V2_OFF + om:.3f},asetpts=PTS-STARTPTS,volume={OPEN_MUSIC_VOL},'
          f'afade=t=in:d=2.5,afade=t=out:st={om - 3.5:.3f}:d=3.5[m];'
          f'[0:a]atrim=0:{V1_VIS_END:.3f},afade=t=in:d=1.5,afade=t=out:st={V1_VIS_END - XFADE:.3f}:d={XFADE},'
          f'adelay={int(T_V1 * 1000)}:all=1[a];'
          f'[1:a]atrim={V2_OFF}:{V2_LEN:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,'
          f'afade=t=out:st={V2_LEN - V2_OFF - 1.5:.3f}:d=1.5,adelay={int(T_V2 * 1000)}:all=1[b];'
          f'[3:a]afade=t=in:d=0.4,afade=t=out:st={BLESS_LEN - 2.0:.3f}:d=2.0,adelay={int(T_BLESS * 1000)}:all=1[c];'
          f'[m][a][b][c]amix=inputs=4:normalize=0,apad,atrim=0:{TOTAL:.3f}[o]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a1, '-i', a2, '-i', a2, '-i', os.path.join(B, 'bless.mp4'), '-filter_complex', fc, '-map', '[o]',
                    '-ar', '48000', '-ac', '2', path], check=True)

def main():
    clips = build()
    if sys.argv[2] == '--stills':
        for s in sys.argv[3].split(','):
            t = float(s)
            for c in clips:
                if isinstance(c, Singing): c.rd = None
                if isinstance(c, Bless): c.p = None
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
