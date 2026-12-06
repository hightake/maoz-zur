# בניית הסרטון

```bash
# 1. איחוד קטעי HLS
ffmpeg -allowed_extensions ALL -i ../video/v1/index.m3u8 -c copy BUILD/v1.mp4
ffmpeg -allowed_extensions ALL -i ../video/v2/index.m3u8 -c copy BUILD/v2.mp4
# 2. נייר, דפי מילים ושקפי טקסט
python3 make_paper.py BUILD/paper.png
node render_lyrics.js BUILD/lyrics
node render_slides.js BUILD/slides
# 3. הרכבה
python3 compose.py BUILD OUT.mp4            # סרטון מלא
python3 compose.py BUILD --stills 5,90,300  # תמונות בדיקה
```

- `lyrics.json` – מילות השיר (בתים א׳–ה׳).
- `compose.py` – ציר הזמן, זמני השורות (לפי קבצים של 45.045 שנ'), פריסה.
- `assets/photos/` – התמונות אחרי פיצול, סיבוב, חיתוך וניקוי.
- `assets/fonts/` – Frank Ruhl Libre, David Libre (OFL, מ-google/fonts).
