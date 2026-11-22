S = '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad'
src = open(S + '/src/render_r.py').read()
lines = src.split('\n')
head = '\n'.join(lines[:343])          # file lines 1..343 (through progress())
mid = '\n'.join(lines[346:376])        # fPB .. big_front
tail = '\n'.join(lines[452:])          # main loop onwards
D = S + '/gh/drive/'
head = head.replace('DUR = 43.30', 'DUR = 54.60').replace('/rprep/', '/gprep/').replace("/rwords.json", "/gwords.json")
a = head.index('VSRC = {'); b = head.index('def vspec')
head = head[:a] + f'''PV = f'fps={{FPS}},scale={{W}}:{{H}}'
VSRC = {{
    'room': ('{D}IMG_9279.MOV', 0.0, PV), 'buf': ('{D}IMG_9280.MOV', 0.0, PV), 'food': ('{D}IMG_9284.MOV', 0.0, PV),
    'night': ('{D}IMG_9224.MOV', 0.0, PV), 'lobby': ('{D}IMG_9290.MOV', 0.0, PV),
    'drone': ('{D}DJI_20261119145441_0002_D.MP4', 0.0, f"fps={{FPS}},scale=-2:{{H}},crop={{W}}:{{H}}:'(iw-{{W}})*(0.12+0.76*t/4.2)':0"),
}}
''' + head[b:]
a = head.index('SHOTS = ['); b = head.index('CUTS =')
head = head[:a] + '''SHOTS = [
    (0.00, 1.51, 'photo', 'pool3', 1.15, 1.02, (.5, .5), (.5, .5)),
    (1.51, 3.38, 'video', 'room@0.0', 1.00, 1.08, None, None),
    (3.38, 5.94, 'photo', 'facade_low', 1.12, 1.00, (.5, .5), (.5, .5)),
    (5.94, 8.82, 'video', 'buf@0.5', 1.00, 1.08, None, None),
    (8.82, 10.12, 'video', 'food@0.5', 1.05, 1.15, None, None),
    (10.12, 12.86, 'video', 'night@0.8', 1.00, 1.06, None, None),
    (12.86, 15.25, 'photo', 'woman', 1.00, 1.10, (.5, .45), (.5, .42)),
    (15.25, 17.55, 'photo', 'front', 1.08, 1.00, (.5, .5), (.5, .5)),
    (17.55, 20.90, 'photo', 'poolpair', 1.00, 1.10, (.5, .5), (.5, .5)),
    (20.90, 23.20, 'video', 'lobby@3.5', 1.00, 1.06, None, None),
    (23.20, 25.03, 'photo', 'lobby', 1.08, 1.00, (.5, .5), (.5, .5)),
    (25.03, 28.37, 'video', 'buf@6.0', 1.00, 1.06, None, None),
    (28.37, 30.86, 'video', 'buf@14.0', 1.04, 1.12, None, None),
    (30.86, 34.08, 'video', 'food@3.0', 1.00, 1.10, None, None),
    (34.08, 36.22, 'photo', 'stairs', 1.00, 1.08, (.5, .5), (.5, .45)),
    (36.22, 39.58, 'video', 'room@8.0', 1.00, 1.06, None, None),
    (39.58, 41.92, 'video', 'lobby@8.0', 1.00, 1.05, None, None),
    (41.92, 44.98, 'video', 'drone@0.0', 1.00, 1.00, None, None),
    (44.98, 46.65, 'photo', 'balc_mtn', 1.08, 1.00, (.5, .5), (.5, .5)),
    (46.65, 49.20, 'photo', 'mid', 1.00, 1.10, (.5, .5), (.5, .45)),
    (49.20, 50.80, 'photo', 'pool3b', 1.08, 1.00, (.5, .5), (.5, .5)),
    (50.80, DUR + 1, 'photo', 'balc_pool', 1.00, 1.08, (.5, .5), (.5, .5)),
]
''' + head[b:]
a = head.index("    if key == 'SAVITRI':"); b = head.index("    if lay.width > W + 40")
head = head[:a] + '''    if key == '3LOG':
        lay = gradient_text('3 LOG', fA(380), (255, 236, 150), (255, 110, 30), spacing=8)
    elif key == 'PRICE':
        lay = gradient_text('₹3,505', F('PoppinsBlack-Regular', 250), (255, 236, 150), (255, 110, 30), spacing=4)
''' + head[b:]
TDEF = """
T_KAMRA = wt('kamra', 12.8); T_ADU = wt('adults'); T_TOT = wt('₹3,505', 15.0); T_SAAF = wt('saaf'); T_LUX = wt('luxury')
T_UNL2 = wt('unlimited', 25.0); T_KHA = wt('khaayein'); T_CHH = wt('chhodein'); T_AUTO = wt('auto'); T_COM = wt('comment'); T_FOL = wt('follow')
T_MENU = wt('menu'); T_ITEMS = wt('items')
"""
OV = open(S + '/src/overlays_g.txt').read()
tail = tail.replace("    if 0 <= t - 15.6 < 0.15: fl = max(fl, 0.8 * (1 - (t - 15.6) / 0.15))\n    if 0 <= t - 20.2 < 0.15: fl = max(fl, 0.8 * (1 - (t - 20.2) / 0.15))",
                    "    for c in (3.38, 8.82, 34.08):\n        if 0 <= t - c < 0.15: fl = max(fl, 0.8 * (1 - (t - c) / 0.15))")
assert 'for c in (3.38' in tail
tail = tail.replace("brand_tag(frame, t) if not (t >= 40.2) else None", "brand_tag(frame, t) if not (t >= 50.8) else None")
a = tail.index('RESERVED = ['); b = tail.index('CANDS =')
tail = tail[:a] + '''RESERVED = [
    (0, 1.51, 150, 780), (1.51, 3.38, 150, 500), (3.38, 5.94, 150, 780), (3.38, 5.94, 1720, 1860), (5.94, 8.82, 150, 500), (8.82, 10.12, 300, 540),
    (10.12, 12.86, 140, 500), (12.86, 17.55, 150, 680), (17.55, 20.9, 150, 620), (20.9, 25.03, 220, 580), (25.03, 28.37, 300, 500), (28.37, 30.86, 220, 460),
    (30.86, 34.08, 250, 560), (34.08, 36.22, 300, 500), (36.22, 39.58, 140, 500), (39.58, 41.92, 140, 500), (41.92, 46.65, 140, 620), (46.65, 49.2, 140, 500),
    (49.2, 50.8, 220, 520), (50.8, 99, 1180, 1580)]
''' + tail[b:]
tail = tail.replace("/rcapy.json", "/gcapy.json")
open(S + '/src/render_g.py', 'w').write(head + '\n' + TDEF + mid + '\n' + OV + '\n' + tail)
print('ok')
