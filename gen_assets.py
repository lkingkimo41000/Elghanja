# يُنفَّذ داخل GitHub Actions بعد "npx cap add android"
import os, math, wave, struct, shutil, re
from PIL import Image, ImageDraw

RES = 'android/app/src/main/res'
SR = 22050

# ---------- النغمات ----------
def render(events, total):
    n = int(total * SR); buf = [0.0] * n
    for start, dur, freqs, amp, decay in events:
        i0 = int(start * SR); cnt = int(dur * SR)
        for k in range(cnt):
            if i0 + k >= n: break
            t = k / SR
            env = min(1.0, k / (0.006 * SR)) * min(1.0, (cnt - k) / (0.01 * SR))
            if decay: env *= math.exp(-decay * t)
            v = sum(math.sin(2 * math.pi * f * t) * a for f, a in freqs)
            buf[i0 + k] += v * amp * env
    return buf

def save(name, buf):
    peak = max(1e-9, max(abs(x) for x in buf))
    data = b''.join(struct.pack('<h', int(max(-1, min(1, x / peak * 0.9)) * 32767)) for x in buf)
    for d in ('www/sounds', f'{RES}/raw'):
        os.makedirs(d, exist_ok=True)
        with wave.open(f'{d}/{name}.wav', 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data)

# 1) رنين هاتف كلاسيكي (440+480Hz)
ev = []
for s0 in (0.0, 0.6):
    ev.append((s0, 0.4, [(440, 1), (480, 1)], 0.5, 0))
save('ring1', render(ev, 2.6))
# 2) نغمة موسيقية
notes = [523, 659, 784, 1047, 784, 659, 784, 1047]
ev = [(i * 0.16, 0.15, [(f, 1), (f * 2, 0.3)], 0.5, 6) for i, f in enumerate(notes)]
ev += [(1.4 + i * 0.16, 0.15, [(f, 1), (f * 2, 0.3)], 0.5, 6) for i, f in enumerate(notes[:4])]
save('ring2', render(ev, 2.6))
# 3) جرس
ev = [(i * 0.55, 0.5, [(880, 1), (1760, 0.5), (2640, 0.25)], 0.5, 5) for i in range(4)]
save('ring3', render(ev, 2.6))

# ---------- أيقونة الإشعار الصغيرة (جرس أبيض) ----------
os.makedirs(f'{RES}/drawable', exist_ok=True)
S = 96; im = Image.new('RGBA', (S * 4, S * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.pieslice((88, 60, 296, 340), 180, 360, fill='white')
d.rectangle((88, 200, 296, 300), fill='white')
d.polygon([(56, 300), (328, 300), (328, 332), (56, 332)], fill='white')
d.ellipse((160, 336, 224, 376), fill='white')
d.ellipse((172, 30, 212, 70), fill='white')
im.resize((S, S), Image.LANCZOS).save(f'{RES}/drawable/ic_stat_ghanja.png')

# ---------- أيقونة التطبيق (خيمة الغنجة) ----------
for p in os.listdir(RES):
    if p.startswith('mipmap-'): shutil.rmtree(f'{RES}/{p}')
for f in (f'{RES}/drawable-v24/ic_launcher_foreground.xml', f'{RES}/drawable/ic_launcher_background.xml'):
    if os.path.exists(f): os.remove(f)
from PIL import ImageChops
src_path = 'icon-source.jpg' if os.path.exists('icon-source.jpg') else 'assets/icon-source.jpg'
src = Image.open(src_path).convert('RGB')
bg = (10, 10, 10)
rch, gch, bch = src.split()
mx = ImageChops.lighter(ImageChops.lighter(rch, gch), bch)
x0, y0, x1, y1 = mx.point(lambda v: 255 if v > 90 else 0).getbbox()
cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
r = max(x1 - x0, y1 - y0) // 2 + 8
W = src.size[0]
m = Image.new('L', (W * 2, W * 2), 0)
ImageDraw.Draw(m).ellipse((W - r * 2 + (cx - W // 2) * 2, W - r * 2 + (cy - W // 2) * 2, W + r * 2 + (cx - W // 2) * 2, W + r * 2 + (cy - W // 2) * 2), fill=255)
m = m.resize((W, W), Image.LANCZOS)
circ = src.convert('RGBA'); circ.putalpha(m)
circ = circ.crop((cx - r, cy - r, cx + r, cy + r))
for dn, f in {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}.items():
    os.makedirs(f'{RES}/mipmap-{dn}', exist_ok=True)
    c = int(108 * f); lg = int(c * 0.70)
    fg = Image.new('RGBA', (c, c), (0, 0, 0, 0)); l = circ.resize((lg, lg), Image.LANCZOS)
    fg.paste(l, ((c - lg) // 2, (c - lg) // 2), l); fg.save(f'{RES}/mipmap-{dn}/ic_launcher_fg.png')
    s = int(48 * f); sq = Image.new('RGBA', (s, s), bg + (255,))
    l2 = circ.resize((int(s * 0.92),) * 2, Image.LANCZOS)
    sq.paste(l2, ((s - l2.width) // 2, (s - l2.width) // 2), l2); sq.convert('RGB').save(f'{RES}/mipmap-{dn}/ic_launcher.png')
    rd = Image.new('RGBA', (s, s), bg + (255,)); l3 = circ.resize((s, s), Image.LANCZOS)
    rd.paste(l3, (0, 0), l3)
    rm = Image.new('L', (s * 4, s * 4), 0); ImageDraw.Draw(rm).ellipse((0, 0, s * 4 - 1, s * 4 - 1), fill=255); rm = rm.resize((s, s), Image.LANCZOS)
    rd.putalpha(rm); rd.save(f'{RES}/mipmap-{dn}/ic_launcher_round.png')
os.makedirs(f'{RES}/mipmap-anydpi-v26', exist_ok=True)
xml = '<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n<background android:drawable="@color/ghanja_icon_bg"/>\n<foreground android:drawable="@mipmap/ic_launcher_fg"/>\n</adaptive-icon>\n'
for n in ('ic_launcher', 'ic_launcher_round'):
    open(f'{RES}/mipmap-anydpi-v26/{n}.xml', 'w').write(xml)
os.makedirs(f'{RES}/values', exist_ok=True)
open(f'{RES}/values/ghanja_icon_bg.xml', 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n<color name="ghanja_icon_bg">#%02X%02X%02X</color>\n</resources>\n' % bg)

# ---------- صلاحيات أندرويد والخدمة الخلفية ----------
mf = 'android/app/src/main/AndroidManifest.xml'
s = open(mf, encoding='utf-8').read()
if 'xmlns:tools' not in s:
    s = s.replace('<manifest ', '<manifest xmlns:tools="http://schemas.android.com/tools" ', 1)
perms = ['POST_NOTIFICATIONS', 'FOREGROUND_SERVICE', 'FOREGROUND_SERVICE_DATA_SYNC', 'WAKE_LOCK', 'VIBRATE', 'USE_FULL_SCREEN_INTENT', 'RECEIVE_BOOT_COMPLETED']
add = ''.join(f'    <uses-permission android:name="android.permission.{p}" />\n' for p in perms if f'android.permission.{p}"' not in s)
s = s.replace('<application', add + '    <application', 1)
svc = ('        <service android:name="io.capawesome.capacitorjs.plugins.foregroundservice.AndroidForegroundService" '
       'android:foregroundServiceType="dataSync" android:exported="false" tools:replace="android:foregroundServiceType" />\n'
       '        <receiver android:name="io.capawesome.capacitorjs.plugins.foregroundservice.NotificationActionBroadcastReceiver" android:exported="false" />\n')
if 'AndroidForegroundService' not in s:
    s = s.replace('</application>', svc + '    </application>', 1)
open(mf, 'w', encoding='utf-8').write(s)
print('assets ready')
