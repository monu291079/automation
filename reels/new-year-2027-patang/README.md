# New Year 2027 reel: "Pehli patang"

1080 × 1920, 30 fps, 30 s. Text and code-drawn animation only, no footage or AI clips.
Audio is the voice only (music removed from the supplied video), normalized to -14 LUFS.

- `composition.html`: all drawing; caption words and their times are in `CAP`
- `node render.mjs`: writes `out/new_year_2027_patang_lyric_reel.mp4` (kite scenes, lyric-style captions)
- `node render.mjs --black`: writes `out/new_year_2027_black_lyric_reel.mp4` (captions on black)
- `out/new_year_2027_patang_reel.mp4`: first version, Rozha One captions (composition in git history)
- `post_caption.txt`: Instagram caption
- `node render.mjs --stills 1,8,20`: stills only (needs Playwright and ffmpeg)

Fonts: Rozha One, Baloo 2, Kalam, Kaushan Script, Oooh Baby (SIL Open Font License).
