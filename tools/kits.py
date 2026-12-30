"""แปลงไฟล์ตัวละครจาก nanoka เป็นข้อความอังกฤษเต็ม รูปแบบเดียวกับ hsr/en.json และ zzz/en.json"""
import re

# ---------------------------------------------------------------- HSR
TAG = {'SingleAttack': 'Single Target', 'AoEAttack': 'AoE', 'Support': 'Assist', 'Defence': 'Defense', 'MazeAttack': ''}
PATH = {'Warrior': 'Destruction', 'Rogue': 'Hunt', 'Mage': 'Erudition', 'Shaman': 'Harmony', 'Warlock': 'Nihility',
        'Knight': 'Preservation', 'Priest': 'Abundance', 'Memory': 'Remembrance'}
STAT = {'AttackAddedRatio': 'ATK', 'DefenceAddedRatio': 'DEF', 'HPAddedRatio': 'HP', 'SpeedDelta': 'SPD',
        'CriticalChanceBase': 'CRIT Rate', 'CriticalDamageBase': 'CRIT DMG', 'BreakDamageAddedRatioBase': 'Break Effect',
        'ElationDamageAddedRatioBase': 'Elation', 'StatusProbabilityBase': 'Effect Hit Rate', 'StatusResistanceBase': 'Effect RES'}
LV = {15: 10, 10: 6, 2: 1, 9: 6}  # Skill/Ultimate/Talent Lv.10, Basic กับ Memosprite Lv.6


def tidy(s):
    s = re.sub(r'<icon[^>]*>', '', s)
    s = re.sub(r'</?(unbreak|u|b|i|align|size|nobr|color)\b[^>]*>', '', s)
    s = s.replace('\\n', '\n').replace('\xa0', ' ').replace('{NICKNAME}', 'Trailblazer')
    s = re.sub(r'\{F#([^}]*)\}\{M#([^}]*)\}', r'\2', s)
    s = re.sub(r'\{M#([^}]*)\}\{F#([^}]*)\}', r'\1', s)
    s = '\n'.join(re.sub(r'[ \t]+', ' ', x).strip() for x in s.split('\n'))
    return re.sub(r'\n{2,}', '\n', s).strip()


def fill(s, params):
    def one(m):
        i = int(m[1]) - 1
        if i >= len(params):
            return m[0]
        v = params[i] * (100 if m[3] else 1)
        if m[2] == 'i':
            t = f'{round(v, 3):g}' if abs(v - round(v)) > 1e-4 else f'{round(v)}'
        else:
            t = f'{v + 1e-9:.{int(m[2][1:])}f}'
        return t + (m[3] or '')
    s = re.sub(r'#(\d+)\[(i|f\d)\]((?:</?[a-z]+[^>]*>)*)%', r'#\1[\2]%\3', s or '')
    return tidy(re.sub(r'#(\d+)\[(i|f\d)\](%?)', one, s))


def hsr_kit(d, terms):
    """คืน {'s','tr','e','st','m','ex'} จากไฟล์ตัวละครหนึ่งตัว ตัวที่มีแบบปรับแล้ว (enhanced) ใช้แบบปรับแล้ว"""
    new = list(d['enhanced'].values())[-1] if d.get('enhanced') else {}

    every = {**d['skills'], **(new.get('skills') or {})}

    def text_of(s, params):
        # บางช่องอ้างถึงข้อความของสกิลอื่นตามเลเวล
        def ref(m):
            k = every.get(m[1])
            return f"• {k['name']}: " + fill(k['desc'], k['level'][m[2]]['param_list']) if k and m[2] in k['level'] else m[0]
        return fill(re.sub(r'#?\{series_ref_skill_desc:\w+,(\d+),(\d+)\}', ref, s or ''), params)

    def extra(x):
        out = []
        for i, t in (x.get('extra') or {}).items():
            text = fill(t.get('desc'), t.get('param') or [])
            if t.get('name') and text:
                terms[str(i)] = [tidy(t['name']), text]
                out.append(int(i))
        return out

    def ent(kind, name, text, tag='', lv=0, x=()):
        e = {'t': kind, 'n': name, 'd': text}
        if tag:
            e['g'] = tag
        if lv:
            e['l'] = lv
        if x:
            e['x'] = list(x)
        return e

    def skills(table):
        out, seen = [], set()
        for k in table.values():
            if k['type'] == 'MazeNormal' or not k.get('desc'):
                continue
            top = len(k['level'])
            use = LV.get(top, top)
            lv = k['level'].get(str(use)) or list(k['level'].values())[-1]
            text, name = fill(k['desc'], lv['param_list']), tidy(k['name'] or '')
            if (name, text) in seen:
                continue
            seen.add((name, text))
            out.append(ent(k.get('type_name') or '?', name, text, TAG.get(k['tag'], k['tag'] or ''), use if top > 1 else 0, extra(k)))
        return out

    kit = {'s': skills(new.get('skills') or d['skills'])}
    memo = d.get('memosprite') or {}
    if memo.get('skills'):
        kit['s'] += skills(memo['skills'])
        kit['m'] = tidy(memo['name'])
    for g in (d.get('unique') or {}).values():
        kit['s'].append(ent('Global', tidy(g['name']), fill(g['desc'], g.get('param') or []), TAG.get(g['tag'], g['tag']), 0, extra(g)))
    order = []
    for e in kit['s']:
        if e['t'] not in order:
            order.append(e['t'])
    kit['s'].sort(key=lambda e: order.index(e['t']))
    kit['tr'], stat = [], {}
    for point in (new.get('skill_trees') or d['skill_trees']).values():
        p = list(point.values())[0]
        if p['point_type'] == 1:
            for x in p['status_add_list']:
                stat[x['property_type']] = stat.get(x['property_type'], 0) + x['value']
        elif p['point_type'] != 2 and p.get('point_desc'):
            kit['tr'].append(ent('Trace', tidy(p['point_name'] or ''), fill(p['point_desc'], p['param_list']), '', 0, extra(p)))
    if stat:
        kit['st'] = [f'SPD +{v:g}' if k == 'SpeedDelta' else f'{STAT.get(k) or element(k[:-10]) + " DMG"} +{round(v * 100, 1):g}%' for k, v in stat.items()]
    kit['e'] = [ent('E', tidy(r['name'] or ''), text_of(r['desc'], r['param_list']), '', 0, extra(r)) for r in (new.get('ranks') or d['ranks']).values()]
    for r in (d.get('ex_ranks') or {}).values():
        kit['ex'] = ent('EX', tidy(r['name']), fill(r['desc'], r.get('param_list') or r.get('param') or []))
    return kit


def element(x):
    return 'Lightning' if x == 'Thunder' else x


def hsr_card(d):
    return {'n': tidy(d['name']), 'el': element(d['damage_type']), 'p': PATH.get(d['base_type'], d['base_type']),
            'r': int(d['rarity'][-1]), 'en': str(d['sp_need'] or 'ไม่ใช้ Energy'), 'spd': round(d['stats']['6']['speed_base'])}


def hsr_ok(k):
    return len(k['e']) == 6 and all(e['d'] for e in k['e']) and len(k['s']) >= 4 and len(k['tr']) >= 2


# ---------------------------------------------------------------- ZZZ
KEY = {'Normal': '[A]', 'Special': '[E]', 'Evade': '[dodge]', 'Switch': '[switch]'}
GROUP = ['basic', 'dodge', 'assist', 'special', 'chain']


def zz(s, terms=()):
    icon = lambda n: KEY.get(n) or ('[EX]' if n.startswith('SpecialReady') else '[Ult]' if n.startswith('Ult') else f'[{n}]')
    s = re.sub(r'<IconMap:Icon_(\w+)>', lambda m: icon(m[1]), s or '')
    s = re.sub(r'<Term:(\d+)></Term>', lambda m: terms.get(m[1], '[?]'), s)
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'\{LAYOUT_FALLBACK#([^}]*)\}', r'\1', s)
    s = re.sub(r'\{LAYOUT_\w+#[^}]*\}', '', s)

    def cal(m):
        e, *mul = m[1].split(',')
        e = re.sub(r'AvatarSkillLevel\(\d+\)', '12', e)
        if not re.fullmatch(r'[-+*/().\d ]+', e):
            return m[0]
        return f'{calc(e) * float(mul[0] if mul else 1):g}'
    s = re.sub(r'\{CAL:([^}]*)\}', cal, s)
    lines = [re.sub(r'\s+([,.;:])', r'\1', re.sub(r'\s+', ' ', x)).strip() for x in s.replace('\\n', '\n').split('\n')]
    return '\n'.join(x for x in lines if x)


def calc(e):
    """บวก ลบ คูณ หาร กับวงเล็บ เท่านั้น"""
    tok = re.findall(r'\d+\.?\d*|[-+*/()]', e)
    pos = [0]

    def peek():
        return tok[pos[0]] if pos[0] < len(tok) else ''

    def atom():
        t = tok[pos[0]]
        pos[0] += 1
        if t == '(':
            v = add()
            pos[0] += 1
            return v
        return -atom() if t == '-' else float(t)

    def mul():
        v = atom()
        while peek() in ('*', '/') and peek():
            t = tok[pos[0]]
            pos[0] += 1
            w = atom()
            v = v * w if t == '*' else v / w
        return v

    def add():
        v = mul()
        while peek() in ('+', '-') and peek():
            t = tok[pos[0]]
            pos[0] += 1
            w = mul()
            v = v + w if t == '+' else v - w
        return v
    return add()


def top(p):
    """ข้อความของเลเวลสูงสุดใน passive หรือ potential"""
    return list(p.values())[-1]


def zzz_kit(d, terms):
    tx = lambda s: zz(s, terms)
    k = {'c': ['', ''], 'ab': '', 'm': [], 'k': []}
    p = (d.get('passive') or {}).get('level') or {}
    if p:
        t = top(p)
        k['c'] = [tx(t['name'][0]), tx(t['desc'][0])]
        k['ab'] = tx(t['desc'][1]) if len(t['desc']) > 1 else ''
    k['m'] = [[tx(m['name']), tx(m['desc'])] for m in (d.get('talent') or {}).values()]
    for g in GROUP:
        rows = [[tx(x['name']), tx(x['desc'])] for x in ((d.get('skill') or {}).get(g) or {}).get('description', []) if x.get('desc')]
        k['k'].append([g, [r for r in rows if r[1]]])
    pot = d.get('potential_detail') or {}
    if pot:
        k['p'] = tx(top(pot).get('desc'))
    return k


def label(x, i):
    x = re.sub(r'\s*(DMG|Daze) Multiplier\s*', ' ', x).strip()
    x = re.sub(r'(?<=Charged) Attack$|(?<=Loop) Phase$', '', x)
    x = re.sub(r'(\d)(?:st|nd|rd|th)[- ]Hit', r'ทีที่ \1', x)
    return {'Light Defensive': 'รับท่าเบา', 'Heavy Defensive': 'รับท่าหนัก', 'Chain Defensive': 'รับท่าต่อเนื่อง'}.get(x, x)


def zzz_mult(d):
    """ตัวคูณดาเมจกับ Daze ที่ Lv.12 : [[ชื่อท่า, [[ส่วน, ดาเมจ, Daze]]]]"""
    out = []
    for g in GROUP:
        for x in ((d.get('skill') or {}).get(g) or {}).get('description', []):
            rows = {}
            for q in x.get('param') or []:
                kind = 1 if 'DMG Multiplier' in q['name'] else 2 if 'Daze Multiplier' in q['name'] else 0
                if not kind or 'Skill:' not in q['desc']:
                    continue

                def val(m):
                    v = (q.get('param') or {}).get(m[1])
                    if not v:
                        raise ValueError(q['desc'])
                    a, b = ('damage_percentage', 'damage_percentage_growth') if m[2] == '1001' else ('stun_ratio', 'stun_ratio_growth')
                    return f'({(v[a] + 11 * v[b]) / 100})'
                try:
                    e = re.sub(r'\{Skill:(\d+),\s*Prop:(100[12])\}', val, q['desc'].replace('{CAL:', '{')).replace('{', '(').replace('}', ')').replace('%', '')
                    n = round(calc(e), 1) if re.fullmatch(r'[-+*/().\d ]+', e) else None
                except (ValueError, IndexError):
                    n = None
                if n is not None:
                    rows.setdefault(label(zz(q['name']), 0), ['', 0, 0])[kind] = n
            if rows:
                out.append([zz(x['name']), [[k, v[1], v[2]] for k, v in rows.items()]])
    return out


def zzz_name(d):
    n = d['name']
    return re.sub(r'^Avatar_(?:Fem|M)ale_Size\d+_', '', n).replace('_', ' ')


def zzz_card(d):
    s, p = d['stats'], d['level']['6']
    c = {x['name']: x['value'] for x in ((d.get('extra_level') or {}).get('6') or {}).get('extra', {}).values()}
    one = lambda x: (list((d.get(x) or {'': ''}).values()) or [''])[0]
    flat = lambda k: int(s[k + ('_max' if k == 'hp' else '')] + s[k + '_growth'] / 10000 * 59 + p['hp_max' if k == 'hp' else k] + c.get({'hp': 'Base HP', 'attack': 'Base ATK', 'defence': 'Base DEF'}[k], 0) + 1e-6)
    el = one('element_type').lower()
    st = {'hp': flat('hp'), 'atk': flat('attack'), 'def': flat('defence'), 'impact': s['break_stun'] + c.get('Impact', 0),
          'cr': round((s['crit'] + c.get('CRIT Rate', 0)) / 100, 1), 'cd': round((s['crit_damage'] + c.get('CRIT DMG', 0)) / 100, 1),
          'am': s['element_abnormal_power'] + c.get('Anomaly Mastery', 0), 'ap': s['element_mystery'] + c.get('Anomaly Proficiency', 0),
          'er': round((s['sp_recover'] + c.get('Base Energy Regen', 0)) / 100, 2), 'pen': round((s['pen_rate'] + c.get('PEN Ratio', 0)) / 100, 1)}
    camp = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', re.sub(r'^Camp(?=[A-Z])', '', one('camp')))
    return {'n': zzz_name(d), 'fn': zzz_name(d), 'r': {4: 'S', 3: 'A'}.get(d['rarity'], '?'), 'el': el, 'sp': one('weapon_type').lower(), 'fa': camp, 'st': st}


def zzz_ok(k):
    return len(k['m']) == 6 and all(b and not placeholder(b) for _, b in k['m']) and k['c'][1] and k['ab'] and all(r for _, r in k['k'])


def placeholder(s):
    return bool(re.fullmatch(r'[A-Za-z]+(_\w+)+|\?+|', s))
