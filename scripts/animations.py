"""Animated GitHub cards. Render sequentially with Pillow and DejaVu Sans."""
from PIL import Image, ImageDraw, ImageFont
import random, math, functools

@functools.lru_cache(None)
def font(n, b):
    return ImageFont.truetype('DejaVuSans' + b + '.ttf', n)

def t(x, y, s, n, c, b='Mono-Bold'):
    d.text((x, y), s, font=font(n, b), fill='#' + c, anchor='lt')

def r(x, y, w, h, c, z=0):
    d.rounded_rectangle((x, y, x + w - 1, y + h - 1), z, '#' + c)

def l(a, c, w=1):
    d.line(a, '#' + c, w)

def dot(x, y, s, c):
    d.ellipse((x - s, y - s, x + s, y + s), '#' + c)

def poly(a, c):
    d.polygon(a, '#' + c)

def grad(a, b):
    for i in range(300):
        c = ''.join(('%02x' % int(int(a[k:k + 2], 16) * (1 - i / 299) + int(b[k:k + 2], 16) * i / 299) for k in (0, 2, 4)))
        r(0, i, 960, 1, c)
w = 'fff6e7'
mint = '6fffd2'
gold = 'ffb751'
ink = '101427'
pink = 'ff93b9'
from pathlib import Path
from math import sin, cos, pi
icons = Path(__file__).resolve().parent / 'icons'

def languages(stats):
    rows = sorted(stats['langs'].items(), key=lambda p: -p[1][0])
    total = sum((v[0] for _, v in rows))
    if not total:
        return []
    if len(rows) > 6:
        rows = rows[:5] + [('Other', (sum((v[0] for _, v in rows[5:])), '#8892ac'))]
    return [(name[:14], round(100 * size / total, 1), (color or '#8892ac').lstrip('#')) for name, (size, color) in rows]

def room():
    grad('231c49', '100f24')
    for x in range(497, 960, 24):
        r(x, 0, 2, 300, '342451')
    r(545, 10, 374, 184, '110f27')
    r(553, 17, 358, 170, '57459b')
    for y, c in enumerate(['38397a', '514694', '7054b0', '9759ac', 'ce709a', 'ed8891']):
        r(553, 17 + 25 * y, 358, 25, c)
    dot(829, 61, 25, 'ffdfac')
    dot(819, 54, 23, '544594')
    for j in range(2):
        for x in range(555, 893, 19):
            h = random.randrange(22, 76) + j * 14
            r(x, 181 - h, 19, h, ['48387e', '292753'][j])
            for y in range(186 - h, 178, 9):
                for k in [3, 11]:
                    if random.random() < 0.36:
                        r(x + k, y, 4, 4, random.choice(['ed9abc', '9898ed', 'ffd594']))
    for i in range(85):
        x = random.randrange(564, 909)
        y = 18 + (random.randrange(150) + f * 5) % 150
        l((x, y, x - 4, y + 10), 'a39ade', 2)
    for x in [663, 791]:
        r(x, 17, 8, 171, '221b43')
    r(553, 85, 358, 5, '221b43')
    r(500, 212, 460, 12, 'cb6a69')
    r(500, 224, 460, 10, '75405f')
    r(505, 234, 450, 66, '211733')
    for x in [610, 744]:
        r(x + 51, 183, 12, 29, '130f26')
        r(x, 120, 124, 82, '100e20')
        r(x + 5, 125, 114, 70, '232850')
        r(x + 5, 125, 114, 5, '6546a0')
        for k in range(9):
            a = x + 12 + k % 3 * 7
            for m in range(3):
                u = random.randrange(8, 25)
                r(a, 136 + k * 6, u, 3, [mint, pink, 'ac91ff', gold][(k + m + f // 6) % 4])
                a += u + 5
    l((520, 210, 551, 153, 527, 112, 570, 82), gold, 5)
    r(512, 207, 42, 5, 'f69a47')
    poly([(562, 77), (588, 78), (608, 107), (548, 107)], 'ed7861')
    r(549, 104, 60, 6, 'ffc375')
    r(568, 110, 22, 5, w)
    for k in range(7):
        x = 916 + random.randrange(-24, 25)
        y = random.randrange(128, 177)
        l((916, 194, x, y), '348985', 4)
        r(x - 6, y, 13, 19, '4fb29a', 5)
    r(898, 181, 36, 31, 'ab5963')
    r(895, 180, 42, 7, 'ff9874')
    r(827, 195, 24, 17, 'ffbc85')
    r(851, 198, 6, 9, 'fdaad0')
    for k in range(6):
        r(836 + int(3 * math.sin(k + f * 0.3927)), 190 - k * 4, 4, 3, 'f8c8bc')
    r(646, 192, 93, 90, '453579', 18)
    r(669, 166, 42, 38, 'ce775f')
    r(653, 118, 71, 64, 'f7a479', 12)
    for x, y, a, b in [(642, 118, 73, 49), (650, 107, 59, 23), (661, 101, 30, 13), (707, 115, 20, 18), (642, 151, 51, 28), (649, 171, 23, 14)]:
        r(x, y, a, b, '211630')
    r(660, 110, 36, 4, '563566')
    r(650, 116, 15, 4, '563566')
    r(719, 150, 5, 8, '221530')
    l((660, 153, 660, 128, 672, 114, 695, 114, 707, 128, 707, 150), 'bc88ff', 6)
    r(690, 139, 24, 32, '120f22', 6)
    r(694, 143, 16, 24, '8660ee', 5)
    r(698, 147, 8, 16, mint, 3)
    r(738, 216, 70, 5, 'cdbaff')
    r(769, 207 + f % 3, 23, 9, 'ffad82')
    l((716, 206, 746, 226, 770, 213), '7654bb', 20)
    r(602, 196, 116, 119, '15112b', 22)
    r(608, 202, 102, 96, '473362', 16)
    r(610, 212, 90, 90, '2a2047', 14)
    t(634, 234, '</>', 23, 'b18aff')

def render_header(cfg, stats, out):
    global im, d, f
    cx, cy = (230, 215)
    base = Image.new('RGB', (1024, 430), '#0e0e13')
    d = ImageDraw.Draw(base)
    for i in range(220, 0, -1):
        k = (1 - i / 220) ** 1.5
        dot(cx, cy, i, '%02x%02x%02x' % (14 + int(k * 67), 14 + int(k * 40), 19 + int(k * 34)))
    d.rounded_rectangle((1, 1, 1022, 428), 17, outline='#28252e', width=2)
    t(466, 59, '~/github', 15, 'aba5b4')
    t(548, 59, '$', 15, mint)
    t(569, 59, 'whoami', 15, 'b6afbf')
    t(463, 94, cfg['name'], 48, 'fffaf4', '-Bold')
    for i, s in enumerate([cfg['location'], cfg['college'].split('|')[0].strip(), cfg['learning']]):
        t(493, 211 + i * 28, s, 16, 'd3cfdb', '')
    d.ellipse((467, 210, 479, 222), outline='#ff9169', width=2)
    dot(473, 216, 2, 'ff9169')
    poly([(467, 219), (479, 219), (473, 227)], 'ff9169')
    l((464, 243, 473, 239, 483, 243, 473, 247, 464, 243), gold, 2)
    l((468, 245, 468, 250, 477, 250, 477, 245), gold, 2)
    poly([(475, 265), (467, 274), (472, 274), (470, 282), (479, 271), (474, 271)], mint)
    r(466, 307, 519, 1, '312b36')
    for x, num, lab in [(466, format(stats['followers'], ','), 'followers'), (582, format(stats['following'], ','), 'following'), (700, format(stats['repos'], ','), 'repositories'), (838, format(stats['total'], ','), 'contributions / yr')]:
        t(x, 330, num, 28, w, '-Bold')
        t(x, 371, lab, 12, 'bcb4c7')

    def ring(x, y, a, c, k=1):
        d.ellipse((x - a, y - a, x + a, y + a), outline='#' + c, width=k)
    mask = Image.new('L', (260, 260))
    ImageDraw.Draw(mask).ellipse((0, 0, 259, 259), 255)
    logos = []
    for key in ['java', 'python', 'tree', 'mysql', 'mongodb']:
        icon = Image.open(icons / (key + '.png')).convert('RGBA')
        icon = icon.crop(icon.getbbox())
        icon.thumbnail((32, 33), Image.Resampling.LANCZOS)
        logos.append(icon)

    def logo(i, x, y):
        icon = logos[i]
        im.paste(icon, (x - icon.width // 2, y - icon.height // 2), icon)
    frames = []
    for f in range(120):
        random.seed(81)
        im = Image.new('RGB', (960, 300))
        d = ImageDraw.Draw(im)
        room()
        pic = im.crop((580, 28, 840, 288))
        im = base.copy()
        d = ImageDraw.Draw(im)
        q = f * 2 * pi / 120
        power = max(0, 1 - abs(f - 60) / 19)
        if power == 0:
            im.paste(pic, (100, 85), mask)
        else:
            random.seed(17)
            for x in range(0, 260, 10):
                for y in range(0, 260, 10):
                    a = x - 125
                    b = y - 125
                    if a * a + b * b > 130 ** 2:
                        continue
                    h = power ** 1.6
                    X = int(100 + x + h * (a * 0.52 + random.uniform(-70, 70)))
                    Y = int(85 + y + h * (b * 0.52 + random.uniform(-65, 65)))
                    s = max(2, round(10 - power * random.uniform(4, 8)))
                    block = pic.crop((x, y, x + 10, y + 10)).resize((s, s))
                    if power > 0.3:
                        block = block.resize((2, 2)).resize((s, s), 0)
                    if 8 < X < 442 and 8 < Y < 414:
                        im.paste(block, (X, Y))
        for i in range(56):
            a = pi * i / 28
            h = 5 + int(18 * (0.5 + 0.5 * sin(7 * a + 3 * q)) ** 3 * (0.7 + 0.3 * cos(3 * a - 5 * q)))
            c = 'ff965d' if h > 18 else 'f9d46b' if h > 13 else '82c880' if h > 8 else '365441'
            l((cx + 143 * cos(a), cy + 143 * sin(a), cx + (143 + h) * cos(a), cy + (143 + h) * sin(a)), c, 5)
        ring(cx, cy, 134, 'ffcd76', 2)
        for i, (s, c) in enumerate([('Java', 'ff936b'), ('Py', 'ffd773'), ('DSA', 'c3a0ff'), ('SQL', '65ccff'), ('MDB', mint)]):
            a = i * 2 * pi / 5 + q * 0.0 + 0.15 * sin(q) + 0.25
            x = round(cx + 192 * cos(a))
            y = round(cy + 187 * sin(a))
            dot(x, y, 21, '181721')
            ring(x, y, 21, '343341')
            logo(i, x, y)
        dot(325, 310, 22, '161622')
        ring(325, 310, 12, 'ff9d65', 2)
        dot(325, 310, 4, 'ffad76')
        for i in range(8):
            a = i * pi / 4 + q
            l((325 + 11 * cos(a), 310 + 11 * sin(a), 325 + 15 * cos(a), 310 + 15 * sin(a)), 'ff9d65', 3)
        s = [cfg['intro'][0], cfg['intro'][1], 'Java · Python · DSA'][f // 40 % 3]
        u = f % 40
        if f >= 100:
            u += 2 * min(4, f - 100)
        n = min(len(s), int(len(s) * max(0, min(1, (u + 1) / 13, (40 - u) / 8)))) if f >= 40 else min(len(s), int(len(s) * (40 - u) / 8))
        if f >= 110:
            n = round(len(cfg['intro'][0]) * (f - 110) / 10)
            s = cfg['intro'][0]
        if 80 <= f < 110:
            for j in range(min(5, (n + 3) // 4)):
                logo(j, 483 + 52 * j, 168)
            frames.append(im)
            continue
        t(466, 161, s[:n], 21, 'ffda80')
        if f % 10 < 7:
            r(468 + round(n * font(21, 'Mono-Bold').getlength('A')), 157, 8, 24, 'ff8544')
        frames.append(im)
    pal = frames[2].quantize(240)
    frames = [i.quantize(palette=pal, dither=0) for i in frames]
    frames[0].save(out / 'hero.gif', save_all=True, append_images=frames[1:], duration=90, loop=0, optimize=False)

def render_chat(cfg, stats, out):
    global im, d, f
    random.seed(81)
    f = 0
    im = Image.new('RGB', (960, 300))
    d = ImageDraw.Draw(im)
    room()
    avatar = im.crop((592, 63, 786, 257)).resize((54, 54), Image.Resampling.LANCZOS)
    mask = Image.new('L', (54, 54))
    ImageDraw.Draw(mask).ellipse((0, 0, 53, 53), 255)
    lines = cfg['chat']
    frames = []
    dur = []

    def frame(n, phase=-1):
        global im, d
        im = Image.new('RGB', (1024, 540), '#0e0e13')
        d = ImageDraw.Draw(im)
        r(1, 1, 1022, 538, '2a2932', 20)
        r(2, 2, 1020, 536, '101015', 19)
        r(14, 13, 996, 76, '1c1c24', 14)
        im.paste(avatar, (30, 24), mask)
        dot(76, 69, 8, '1c1c24')
        dot(76, 69, 5, mint)
        t(99, 30, cfg['name'], 20, w, '-Bold')
        t(100, 59, '@' + cfg['username'], 14, mint, 'Mono')
        t(860, 44, 'ABOUT ME', 15, 'a9a7b9')
        for j in range(3):
            dot(980, 45 + 6 * j, 2, 'bdbacb')
        for i, s in enumerate(lines):
            if i > n or (i == n and phase < 0):
                break
            wait = i == n
            right = i % 2
            width = 78 if wait else round(font(19, '' if right else '-Bold').getlength(s)) + 38
            x = 991 - width if right else 33
            y = 105 + 52 * i
            c = 'ff924e' if right else '25252f'
            r(x, y, width, 42, c, 16)
            edge = x + width if right else x
            sign = 1 if right else -1
            poly([(edge - sign * 13, y + 39), (edge + sign * 5, y + 42), (edge - sign * 1, y + 26)], c)
            fg = '21131b' if right else 'f6f5fa'
            if wait:
                for j in range(3):
                    dot(x + 25 + j * 14, y + 22 - round(5 * math.sin((phase - j) * math.pi / 3)), 4, fg)
            else:
                t(x + 19, y + 12, s, 19, fg, '' if right else '-Bold')
        frames.append(im)
        dur.append(110 if phase >= 0 else 4700 if n == 8 else 2100 if n % 2 == 0 else 840)
    for i in range(8):
        if i:
            for k in range(6):
                frame(i, k)
        frame(i + 1)
    pal = frames[-1].quantize(240)
    frames = [v.quantize(palette=pal, dither=0) for v in frames]
    frames[0].save(out / 'about-me.gif', save_all=True, append_images=frames[1:], duration=dur, loop=0, optimize=False)

def render_keyboard(cfg, stats, out):
    global im, d, f

    def center(x, y, s, n, c, b='Mono-Bold'):
        t(x - round(font(n, b).getlength(s) / 2), y, s, n, c, b)

    def card(x, y, a, b):
        r(x, y, a, b, '303038', 15)
        r(x + 1, y + 1, a - 2, b - 2, '101015', 15)

    def oval(x, y, a, b, c):
        d.ellipse((x - a, y - b, x + a, y + b), '#' + c)

    def tone(c, k):
        return ''.join(('%02x' % int(int(c[i:i + 2], 16) * k) for i in (0, 2, 4)))
    names = [v for group in ('Languages & Frontend', 'Backend', 'Cloud') for v in cfg['stack'][group]]
    keys = [v.lower().replace('.', '') for v in names]
    logos = []
    for key in keys:
        ic = Image.open(icons / ('original-' + key + '.png')).convert('RGBA')
        ic = ic.crop(ic.getbbox())
        ic.thumbnail((52, 52), Image.Resampling.LANCZOS)
        logos.append(ic)
    data = languages(stats)
    current, best = stats['streaks']
    navy = '212530'
    paper = 'eee9dc'
    orange = 'ff632f'
    slate = '54565d'
    im = Image.new('RGB', (1080, 575), '#101117')
    d = ImageDraw.Draw(im)
    r(5, 6, 1070, 565, '#847f74'[1:], 33)
    r(5, 3, 1070, 556, 'c1bcaf', 33)
    r(7, 2, 1066, 550, paper, 32)
    for x in [30, 1050]:
        for y in [26, 528]:
            dot(x, y, 6, 'c9c2b5')
            l((x - 3, y + 3, x + 3, y - 3), '898579', 2)
    for i in range(3):
        r(54 + i * 13, 42, 9, 37, [orange, 'e79528', '229484'][i])
    t(104, 38, 'Tech Stack', 40, navy, '-Bold')
    t(56, 98, cfg['name'].upper(), 17, slate)
    r(401, 28, 432, 99, 'aba798', 18)
    r(405, 32, 424, 91, '20242a', 15)
    for x in range(851, 932, 10):
        r(x, 40, 5, 71, 'bbb6ac', 2)
        r(x, 40, 4, 68, '77756e', 2)
    for i in range(3):
        dot(990, 81 - i * 3, 43, ['aaa598', '383b40', '191b23'][i])
    for i in range(36):
        a = i * pi / 18
        l((990 + 37 * cos(a), 75 + 37 * sin(a), 990 + 41 * cos(a), 75 + 41 * sin(a)), '646570', 2)
    dot(990, 75, 34, '32353c')
    dot(990, 75, 29, '292c34')
    for x, a, s, c in [(39, 423, 'LANGUAGES & FRONTEND', '08786b'), (475, 423, 'BACKEND', 'a64222'), (911, 129, 'CLOUD', '7044bb')]:
        center(x + a // 2, 152, s, 17, c)
        r(x, 178, a, 133, 'ada798', 17)
        r(x + 2, 181, a - 4, 127, '292a31', 15)
    r(39, 336, 1000, 163, 'b9b3a6', 19)
    r(42, 339, 994, 157, navy, 17)
    t(64, 358, 'GITHUB ACTIVITY', 15, 'ff9c66')
    t(578, 358, 'REPOSITORY LANGUAGES', 15, mint)
    r(551, 359, 1, 115, '555967')
    for x, num, label in [(66, format(stats['total'], ','), 'Contrib / yr'), (225, format(stats['commits'], ','), 'Commits / yr'), (385, str(stats['repos']), 'Repositories')]:
        t(x, 391, num, 30, w, '-Bold')
        t(x, 434, label, 15, 'c7cad2', 'Mono')
    t(66, 464, f'Current streak {current} days  •  Best {best} days', 15, mint, 'Mono')
    x = 579
    for i, (s, v, c) in enumerate(data):
        a = max(3, round(425 * v / 100))
        r(x, 389, a, 14, c)
        x += a
        u = 579 + i % 3 * 148
        y = 414 + 36 * (i // 3)
        dot(u + 4, y + 6, 4, c)
        t(u + 16, y, s, 14, w, '')
        t(u + 16, y + 17, str(v) + '%', 12, 'c7cad2', 'Mono')
    center(540, 518, 'M G    /    0 9', 13, '66635e')
    base = im
    frames = []
    for f in range(108):
        im = base.copy()
        d = ImageDraw.Draw(im)
        i = f // 12
        u = f % 12
        a = 2 * pi * f / 108 - 2.4
        c = [mint, 'ff996a', 'be95ff'][i // 4]
        l((990 + 16 * cos(a), 75 + 16 * sin(a), 990 + 27 * cos(a), 75 + 27 * sin(a)), orange, 4)
        t(430, 48, 'KEY 0' + str(i + 1) + ' / 09', 14, c)
        t(429, 77, names[i], 27, w, '-Bold')
        for k in range(18):
            h = round(8 + 36 * (0.5 + 0.5 * sin(f * pi / 9 + k * 0.7)) * (0.72 + 0.28 * cos(k + f * pi / 6)))
            r(657 + 8 * k, 101 - h, 5, h, c, 2)
        for j, (x, ic) in enumerate(zip([96, 199, 302, 405, 532, 635, 738, 841, 975], logos)):
            active = j == i
            down = round(12 * min(1, u / 3, (11 - u) / 3)) if active else 0
            if active:
                r(x - 51, 185, 102, 119, c, 13)
            y = 188 + down
            r(x - 46, y + 3, 92, 110 - down, '89857c', 12)
            r(x - 45, y, 90, 105 - down, 'bbb7ae', 12)
            r(x - 43, y, 86, 88, 'ffffff', 11)
            r(x - 41, y + 2, 82, 84, 'faf8f0' if not active else 'ffffff', 10)
            im.paste(ic, (x - ic.width // 2, y + 43 - ic.height // 2), ic)
            if active:
                r(x - 20, 297, 40, 4, c, 2)
        frames.append(im)
    p = frames[54].quantize(250)
    frames = [v.quantize(palette=p, dither=0) for v in frames]
    frames[0].save(out / 'keyboard.gif', save_all=True, append_images=frames[1:], duration=80, loop=0, optimize=False)

def render(cfg, stats, folder):
    out = Path(folder)
    render_header(cfg, stats, out)
    render_chat(cfg, stats, out)
    render_keyboard(cfg, stats, out)
