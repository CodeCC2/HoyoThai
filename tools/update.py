#!/usr/bin/env python3
"""ดึงข้อมูลตัวละครใหม่ของ HSR กับ ZZZ จาก nanoka แล้วสร้างไฟล์ที่หน้าเว็บอ่าน

  python3 tools/update.py              เช็กทั้งสองเกม ดึงเฉพาะรอบที่ยังไม่มี
  python3 tools/update.py --all        ดึงข้อมูลตัวจริงใหม่ทุกตัว ถึงแพตช์จะไม่เปลี่ยน
  python3 tools/update.py thai hsr ID  บอกว่าแก้สรุปไทยของ ID ให้ตรงข้อความล่าสุดแล้ว

ไม่แตะไฟล์ที่เขียนมือ (chars.json, agents.json, en.json และไฟล์เบต้าเก่า)
ไฟล์ที่เขียน: data/<เกม>.json (ข้อมูลที่จำไว้), <เกม>/auto.json, <เกม>/auto-en.json, <เกม>/ver/<id>.json, รูปของตัวใหม่
แต่ละเกมเขียนเมื่อผ่านการตรวจครบเท่านั้น ถ้าดึงไม่ได้หรือข้อมูลขาด เกมนั้นคงของเดิมไว้ทั้งหมด"""
import copy
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import kits as K

ROOT = Path(__file__).resolve().parent.parent
HOST = 'https://static.nanoka.cc/'
AGENT = 'HoyoThai-updater/1.0 (+https://github.com/CodeCC2/HoyoThai)'
CACHE = os.environ.get('NANOKA_CACHE')  # โฟลเดอร์ไฟล์ตัวอย่าง ใช้ตอนทดสอบเท่านั้น
HAND = {'hsr': 'chars.json', 'zzz': 'agents.json'}
PIC = {'hsr': 'assets/hsr/avatarroundicon/{}.webp', 'zzz': 'assets/zzz/IconRoleCircle{}.webp'}
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))
BLANK = '(ยังไม่มีข้อความในเบต้ารอบนี้)'


class Stop(Exception):
    """ข้อมูลใช้ไม่ได้ หยุดเกมนี้โดยไม่เขียนอะไร"""


def get(path, raw=False):
    if CACHE:
        f = Path(CACHE) / path.replace('/', '_')
        if not f.exists():
            raise Stop(f'ไม่มีไฟล์ทดสอบ {f.name}')
        body = f.read_bytes()
        return body if raw else json.loads(body)
    for n in range(3):
        try:
            time.sleep(0.5 + 5 * n)
            req = urllib.request.Request(HOST + path, headers={'User-Agent': AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            return body if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404, 410, 429):  # ต้นทางไม่ให้หรือไม่มี ไม่ลองซ้ำ
                raise Stop(f'{path} ตอบ {e.code}')
            err = e
        except (OSError, ValueError) as e:
            err = e
    raise Stop(f'{path} ดึงไม่ได้ {err}')


def read(path, empty):
    f = ROOT / path
    return json.loads(f.read_text('utf8')) if f.exists() else empty


def write(path, data):
    f = ROOT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        f.write_bytes(data)
        return
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    json.loads(text)
    tmp = f.with_suffix('.tmp')
    tmp.write_text(text, 'utf8')
    tmp.replace(f)


# ---------------------------------------------------------------- เวอร์ชัน
def ver(b):
    """'3.5.3+214' -> ((3,5,3),214)"""
    v, _, rev = b.partition('+')
    if not re.fullmatch(r'\d+(\.\d+){1,2}', v) or not re.fullmatch(r'\d*', rev):
        raise Stop(f'เลขเวอร์ชันแปลกไป {b!r}')
    return tuple(int(x) for x in v.split('.')), int(rev or 0)


def patch(game, b):
    """แพตช์ที่เบต้ารอบนี้จะออก: HSR 4.8.52 -> 5.0, ZZZ 3.5.3 -> 3.5"""
    (x, y, *z), _ = ver(b)
    if game == 'zzz':
        return f'{x}.{y}'
    return f'{x + 1}.0' if y >= 8 else f'{x}.{y + 1}'


# ---------------------------------------------------------------- เทียบข้อความ
def parts(game, c):
    """แตกข้อมูลหนึ่งตัวเป็นช่องๆ [[หัวข้อ, ข้อความ]] สำหรับเทียบสองรอบ"""
    k, d = c['k'], c['card']
    if game == 'hsr':
        out = [['ค่าพื้นฐาน', f"SPD {d['spd']}\nEnergy {d['en']}"]]
        out += [[f'E{i + 1}', f"{e['n']}\n{e['d']}"] for i, e in enumerate(k['e'])]
        out += [[f"{e['t']}: {e['n']}", e['d']] for e in k['s'] + k['tr']]
        if k.get('ex'):
            out.append(['EX', k['ex']['d']])
        out.append(['Stat Boost', '\n'.join(k.get('st', []))])
    else:
        st = d.get('st') or {}
        out = [['ค่าสเตตัส Lv.60', '\n'.join(f'{a.upper()} {b:g}' for a, b in st.items())], ['Core Skill', k['c'][1]], ['Additional Ability', k['ab']]]
        out += [[f'M{i + 1}', '\n'.join(m)] for i, m in enumerate(k['m'])]
        out += [[n, t] for _, rows in k['k'] for n, t in rows]
        if k.get('p'):
            out.append(['Potential', k['p']])
        out += [['ตัวคูณ ' + n, '\n'.join(f'{a or "หลัก"}: ดาเมจ {b:g}% Daze {q:g}%' for a, b, q in rows)] for n, rows in d.get('x') or []]
    seen = {}
    for p in out:
        seen[p[0]] = seen.get(p[0], 0) + 1
        if seen[p[0]] > 1:
            p[0] += f' ({seen[p[0]]})'
    return out


def changed(a, b):
    """ช่องที่ต่างกัน แยกเป็น [ตัวเลขเปลี่ยนหรือมีแค่ฝั่งเดียว], [เปลี่ยนแค่คำ]"""
    A, B = dict(map(tuple, a)), dict(map(tuple, b))
    num = lambda s: sorted(re.findall(r'\d[\d,.]*', s))
    big, small = [], []
    for h in [*B, *(h for h in A if h not in B)]:
        if A.get(h) != B.get(h):
            (small if h in A and h in B and num(A[h]) == num(B[h]) else big).append(h)
    return big, small


# ---------------------------------------------------------------- หนึ่งเกม
class Game:
    def __init__(self, g, manifest, full):
        self.g, self.m, self.full = g, manifest[g], full
        self.st = read(f'data/{g}.json', {'live': '', 'done': [], 'c': {}, 't': {}})
        self.ids = read('tools/ids.json', {'hsr': {}, 'zzz': {}})[g]
        self.hand = {c['id']: c for c in read(f'{g}/{HAND[g]}', []) if not c.get('todo')}
        self.hist, self.pics, self.log, self.bad = {}, {}, [], 0
        if len(self.hand) < 60:
            raise Stop('ไฟล์ข้อมูลไทยสั้นผิดปกติ')

    # ---- อ่านต้นทาง
    def load(self, build, i, nouns):
        d = get(f'{self.g}/{build}/en/character/{i}.json')
        if self.g == 'hsr':
            return {'card': K.hsr_card(d), 'k': K.hsr_kit(d, self.st['t'])}
        k = K.zzz_kit(d, nouns)
        k['m'] = [[n if n and not K.placeholder(n) else '-', t if not K.placeholder(t) else BLANK] for n, t in k['m']]
        card = K.zzz_card(d)
        card['x'] = K.zzz_mult(d)
        return {'card': card, 'k': k}

    def good(self, c):
        return K.hsr_ok(c['k']) if self.g == 'hsr' else K.zzz_ok(c['k'])

    def nouns(self, build):
        if self.g == 'hsr':
            return {}
        n = {i: K.zz(x['name']) for i, x in get(f'zzz/{build}/en/noun.json').items() if x.get('name')}
        if len(n) < 20:
            raise Stop('รายการศัพท์สั้นผิดปกติ')
        return n

    def index(self, build):
        x = get(f'{self.g}/{build}/character.json')
        if not isinstance(x, dict) or len(x) < 60:
            raise Stop(f'รายชื่อตัวละครของ {build} สั้นผิดปกติ')
        return x

    def slug(self, i, card):
        if i in self.ids:
            return self.ids[i]
        s = re.sub(r'[^a-z0-9]+', '-', card['n'].lower()).strip('-') or f'id-{i}'
        while s in self.ids.values():
            s += f'-{i}'
        self.ids[i] = s
        return s

    def twin(self, i):
        """Trailblazer มีสองเพศข้อมูลเหมือนกัน เก็บตัวเดียว"""
        n = int(i)
        return self.g == 'hsr' and n > 8000 and i not in self.ids and (n % 2 == 0 or str(n + 1) in self.ids)

    # ---- ประวัติ
    def note(self, i, label, build, c):
        s = self.ids[i]
        if s not in self.hist:
            self.hist[s] = read(f'{self.g}/ver/{s}.json', {'v': []})
        v, p = self.hist[s]['v'], parts(self.g, c)
        row = {'l': label, 'b': build, 'at': NOW.strftime('%Y-%m-%d')}
        if v and v[-1]['l'] == label:
            row['at'] = v[-1]['at']
            v.pop()
        old = next((x['s'] for x in reversed(v) if 's' in x), None)
        row.update({'same': 1} if old == p else {'s': p})
        v.append(row)

    # ---- เบต้าหนึ่งรอบ
    def beta(self, build):
        p, (v3, _) = patch(self.g, build), ver(build)
        lst, nouns = self.index(build), self.nouns(build)
        want = {str(i) for i in self.m['new'].get('character', [])} & set(lst)
        want |= {i for i in lst if i not in self.st['c'] or not self.st['c'][i].get('live')}
        for i in sorted(want, key=int):
            if self.twin(i):
                continue
            new = self.load(build, i, nouns)
            if not new['card']['n'] or not (new['k']['s'] if self.g == 'hsr' else any(r for _, r in new['k']['k'])):
                self.log.append(f'{build}: {i} ยังไม่มีข้อความ ข้ามไว้ก่อน')
                continue
            s, c = self.slug(i, new['card']), self.st['c'].get(i)
            n = v3[2] - 50 if self.g == 'hsr' else self.zver(c, p, v3[2], s)
            if n < 1:
                raise Stop(f'นับรอบเบต้าของ {build} ไม่ได้')
            lab = f'เบต้า {p} V{n}'
            if c and c.get('live'):  # ตัวเก่าที่เบต้ากำลังปรับ
                now = {'card': c['card'], 'k': c['k']}
                if not c.get('new') and parts(self.g, now) == parts(self.g, new):
                    continue
                if not c.get('new'):
                    self.note(i, 'ตัวจริง ' + self.st['live'], self.st['live'], now)
                    if self.hand.get(s, {}).get('nf'):
                        c['nth'] = parts(self.g, new)  # สรุปไทยแบบใหม่เขียนจากรอบนี้
                c['new'] = {**new, 'p': p, 'n': n, 'b': build}
            else:
                self.st['c'][i] = c = self.move(c, new, {'p': p, 'n': n, 'z': v3[2], 'b': build})
                if n <= (self.wrote(s, p) or [0])[0]:  # สรุปไทยเขียนจากรอบนี้หรือใหม่กว่า
                    c.pop('th', None), c.pop('edit', None)
            self.note(i, lab, build, new)
            self.log.append(f'{lab}: {s}')

    def try_beta(self, build):
        """เบต้ารอบหนึ่งดึงไม่ได้ ไม่ให้กระทบตัวจริงกับรอบอื่น รอบหน้าลองใหม่เอง"""
        keep = copy.deepcopy((self.st, self.ids, self.hist, self.log))
        try:
            self.beta(build)
            return True
        except (Stop, KeyError, TypeError, IndexError, ValueError, AttributeError) as e:
            self.st, self.ids, self.hist, self.log = keep
            self.log.append(f'เบต้า {build} ข้ามไว้ก่อน: {type(e).__name__} {e}')
            self.bad = 1
            return False

    def zver(self, c, p, z, s):
        """ZZZ นับ V1 จาก build แรกที่มีตัวนั้น"""
        if c and c.get('p') == p:
            return c['n'] + z - c['z']
        w = self.wrote(s, p)  # มีสรุปมืออยู่แล้ว ใช้เลขเดิมเป็นหลัก
        return w[0] + z - w[1] if w else 1

    def wrote(self, s, p):
        """สรุปไทยของตัวเบต้า ZZZ เขียนจากรอบไหน: (V, เลข build ตัวท้าย)"""
        h = self.hand.get(s, {})
        m = re.search(r'V(\d+) \(build ([\d.]+)\.(\d+)\)', h['b'][1]) if self.g == 'zzz' and h.get('b') else None
        return (int(m[1]), int(m[3])) if m and m[2] == p else None

    def move(self, c, new, extra):
        """ข้อความใหม่เข้ามาแทน จำข้อความที่สรุปไทยอ้างอยู่ไว้ถ้าไม่ตรงกันแล้ว"""
        c = c or {}
        out = {**{k: c[k] for k in ('th', 'edit') if k in c}, **new, **extra}
        if c.get('k'):
            old, now = parts(self.g, c), parts(self.g, new)
            if old != now:
                out['edit'] = 1
                out.setdefault('th', old)
            if out.get('th') == now:
                del out['th']
        return out

    # ---- แพตช์ที่ปล่อยแล้ว
    def live(self, v):
        lst, nouns = self.index(v), self.nouns(v)
        gone = [i for i, c in self.st['c'].items() if c.get('live') and i not in lst]
        if gone:
            raise Stop(f'ตัวจริงหายไปจากรายชื่อ {gone[:5]}')
        first = not self.st['live']
        for i in sorted(lst, key=int):
            if self.twin(i):
                continue
            new, c = self.load(v, i, nouns), self.st['c'].get(i)
            if not self.good(new):
                if c and c.get('live'):
                    raise Stop(f'{v}: ข้อมูลของ {self.ids.get(i, i)} ขาด')
                self.log.append(f'{v}: {i} ข้อมูลยังไม่ครบ ข้ามไว้ก่อน')
                continue
            s = self.slug(i, new['card'])
            if first and s not in self.hand:
                self.log.append(f'{v}: {s} ยังไม่มีสรุปไทย')
            same = c and parts(self.g, c) == parts(self.g, new)
            if not first and not same:
                if c and c.get('live') and not c.get('new'):
                    self.note(i, 'ตัวจริง ' + self.st['live'], self.st['live'], c)
                self.log.append(f'ตัวจริง {v}: {s} ' + ('เปลี่ยน' if c else 'ใหม่'))
            if not first and (not same or not c.get('live')):
                self.note(i, 'ตัวจริง ' + v, v, new)
            out = self.move(c, new, {'live': v, **({'rel': c['rel']} if c and c.get('rel') else {})})
            if c and c.get('nth'):  # ตัวที่เคยปรับในเบต้า ตอนนี้ปล่อยแล้ว
                out['nl'], out['nth'] = 1, c['nth']
            elif c and c.get('nl'):
                out['nl'], out['nth'] = 1, c['nth']
            self.st['c'][i] = out
        self.st['live'] = v
        self.st['since'] = NOW.strftime('%Y-%m-%d')

    # ---- ทั้งรอบ
    def run(self):
        live, avail = self.m['live'], list(dict.fromkeys([*self.m['available'], self.m['latest']]))
        before = len(self.st['c'])
        if self.st['live'] and ver(live) < ver(self.st['live']):
            raise Stop(f'แพตช์ย้อนกลับจาก {self.st["live"]} เป็น {live}')
        todo = sorted((b for b in avail if len(ver(b)[0]) == 3 and b not in self.st['done']), key=ver)
        last = {ver(b)[0]: b for b in todo}  # รอบเดียวกันมีหลายรุ่นย่อย ใช้รุ่นล่าสุด
        self.st['done'] += [b for b in todo if last[ver(b)[0]] != b]
        todo = list(last.values())
        lv = ver(live)[0]
        beta = lambda b: ver(b)[0][:2] > lv if self.g == 'zzz' else ver(b)[0][:2] >= lv
        if self.st['live']:  # เบต้าของแพตช์ที่เพิ่งปล่อย ถ้ายังไม่ได้เก็บก็เก็บก่อน
            for b in todo:
                if not beta(b):
                    self.try_beta(b)
                    self.st['done'].append(b)  # แพตช์ปล่อยแล้ว ไม่ต้องย้อนมาลองอีก
        if live != self.st['live'] or self.full:
            self.live(live)
        for b in todo:
            if b not in self.st['done'] and (not beta(b) or self.try_beta(b)):
                self.st['done'].append(b)
        self.st['done'] = self.st['done'][-40:]
        if len(self.st['c']) < before:
            raise Stop('จำนวนตัวละครลดลง')
        self.pictures()

    def pictures(self):
        for i, c in self.st['c'].items():
            s = self.ids[i]
            if (ROOT / self.g / 'img' / f'{s}.webp').exists():
                continue
            try:
                b = get(PIC[self.g].format(i), raw=True)
                if b[:4] == b'RIFF' and b[8:12] == b'WEBP' and len(b) < 200_000:
                    self.pics[f'{self.g}/img/{s}.webp'] = b
            except Stop as e:
                self.log.append(f'ไม่มีรูปของ {s} ({e})')  # หน้าเว็บโชว์ชื่อธาตุแทน

    # ---- ไฟล์ที่หน้าเว็บอ่าน
    def site(self):
        cards, flags, en, over = [], {}, {}, {}
        for i, c in self.st['c'].items():
            s, h, u, now = self.ids[i], self.hand.get(self.ids[i]), {}, parts(self.g, c)
            wait = c.get('rel', '') > NOW.strftime('%Y-%m-%d')  # อยู่ในไฟล์แพตช์แล้วแต่ยังไม่ถึงวันเปิด
            lab = ('แพตช์ ' if wait else 'ตัวจริง ') + c['live'] if c.get('live') else f"เบต้า {c['p']} V{c['n']}"
            if s in self.hist or (ROOT / self.g / 'ver' / f'{s}.json').exists():
                u['h'] = 1
            if not c.get('live'):
                u['v'] = c['n']
            if not h:
                cards.append(self.blank(s, c))
            else:
                if c.get('th'):
                    u['d'], u['w'] = changed(c['th'], now)
                    u['l'] = lab
                if h.get('b') and c.get('live') and not wait:
                    u['rel'] = 1
                if self.g == 'zzz' and (not h.get('x') or c.get('edit')):
                    over[s] = {'x': c['card']['x'], 'st': {**(h.get('st') or {}), **c['card']['st']}}
                elif self.g == 'hsr' and h['spd'] != c['card']['spd']:
                    over[s] = {'spd': c['card']['spd']}
            if not h or c.get('edit'):
                en[s] = copy.deepcopy(c['k'])
            n = c.get('new')
            if n:
                np = parts(self.g, n)
                big, small = changed(now, np)
                u['nf'] = {'p': n['p'], 'v': n['n'], 'd': big + small}
                if c.get('nth') and c['nth'] != np:
                    u['nf']['c'] = sum(changed(c['nth'], np), [])
                if self.g == 'hsr' and (not (h and h.get('nf')) or 'c' in u['nf']):
                    en[s] = {**copy.deepcopy(c['k']), 'nf': n['k']}
            elif c.get('nl'):
                u['nl'] = c['live']
                if c['nth'] == now:  # สรุปไทยแบบใหม่ตรงกับตัวจริงแล้ว
                    for k in ('d', 'w', 'l'):
                        u.pop(k, None)
                else:
                    u['d'], u['w'] = changed(c['nth'], now)
                    u['l'] = lab
            if u:
                flags[s] = u
        cards.sort(key=lambda c: c['n'].lower())
        need = {str(x) for k in en.values() for q in [k, k.get('nf') or {}] for g in ('s', 'tr', 'e') if self.g == 'hsr' for e in q.get(g, []) for x in e.get('x', [])}
        return ({'at': NOW.strftime('%Y-%m-%d %H:%M'), 'live': self.st['live'], 'beta': self.m['latest'], 'c': cards, 'u': flags, 'o': over},
                {'c': en, 't': {k: v for k, v in self.st['t'].items() if k in need}})

    def blank(self, s, c):
        d, k = c['card'], c['k']
        if self.g == 'hsr':
            out = {'id': s, 'a': '', **d, 's': '', 'e': [[e['n'], ''] for e in k['e']], 'k': []}
            tag = c.get('p')
        else:
            out = {'id': s, 'a': '', 'k': [], 'm': [[n, ''] if j not in (2, 4) else 0 for j, (n, _) in enumerate(k['m'])], 's': '', 'c': '', 'ab': ['', ''], **d}
            tag = [f"เบต้า {c.get('p')}", f"ข้อมูลเบต้า {c.get('p')} V{c.get('n')} (build {c.get('b', '').split('+')[0]}) ยังไม่ปล่อย ตัวเลขอาจเปลี่ยน"]
        if not c.get('live'):
            out['b'] = tag
        return {**out, 'auto': 1}

    def save(self):
        front, en = self.site()
        n = len(self.hand) + len(front['c'])
        if n < len(self.hand) or len(self.st['c']) < len(self.hand):
            raise Stop('จำนวนตัวละครน้อยกว่าบนเว็บ')
        ids = read('tools/ids.json', {'hsr': {}, 'zzz': {}})
        ids[self.g] = self.ids
        write(f'{self.g}/auto.json', front)
        write(f'{self.g}/auto-en.json', en)
        for s, h in self.hist.items():
            write(f'{self.g}/ver/{s}.json', h)
        for f, b in self.pics.items():
            write(f, b)
        write(f'data/{self.g}.json', self.st)
        (ROOT / 'tools/ids.json').write_text(json.dumps(ids, ensure_ascii=False, indent=1) + '\n', 'utf8')
        home = ROOT / 'index.html'
        word = {'hsr': 'ตัวละคร', 'zzz': 'เอเจนต์'}[self.g]
        t = home.read_text('utf8')
        home.write_text(re.sub(r'<p>\d+ ' + word, f'<p>{n} {word}', t), 'utf8')
        return n


def main(argv):
    if argv[:1] == ['thai']:
        g, s = argv[1:3]
        st, ids = read(f'data/{g}.json', None), read('tools/ids.json', None)[g]
        c = st['c'][next(i for i, x in ids.items() if x == s)]
        c.pop('th', None)
        if c.get('new') and c.get('nth'):
            c['nth'] = parts(g, c['new'])
        elif c.get('nl'):
            c.pop('nl'), c.pop('nth')
        write(f'data/{g}.json', st)
        print(f'{s}: ถือว่าสรุปไทยตรงกับข้อความล่าสุดแล้ว รัน update.py อีกครั้งเพื่ออัปเดตหน้าเว็บ')
        return 0
    bad, text = 0, []
    try:
        manifest = get('manifest.json')
    except Stop as e:
        print('ดึงรายการเวอร์ชันไม่ได้:', e)
        return 1
    for g in ('hsr', 'zzz'):
        try:
            game = Game(g, manifest, '--all' in argv)
            game.run()
            n = game.save()
            bad |= game.bad
            text.append(f'**{g.upper()}** {n} ตัว ตัวจริง {game.st["live"]} เบต้าล่าสุด {game.m["latest"]}: ' + ('; '.join(game.log) or 'ไม่มีอะไรใหม่'))
        except (Stop, KeyError, TypeError, IndexError, ValueError, AttributeError) as e:
            bad = 1
            text.append(f'**{g.upper()}** ไม่ได้อัปเดต คงของเดิมไว้: {type(e).__name__} {e}')
    print('\n\n'.join(text))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf8') as f:
            f.write('\n\n'.join(text) + '\n')
    return bad


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
