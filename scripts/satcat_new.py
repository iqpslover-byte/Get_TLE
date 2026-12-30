# -*- coding: utf-8 -*-
"""SATCAT の新着 → data/satnew.json（アプリの NEW 用）と _new_satcat.md（Issue＝メールの文面・コミットしない）。
登録日を取る時＝fetch_debut.py が note() を呼ぶ（前の控え debut.json に無い番号＝新着）。
毎回＝このファイルを直接流す。satcat.json と控えを比べるだけ＝Space-Track へは問い合わせない（登録日は次に取った時に埋まる）。
fetch-tle.yml と fetch-debut.yml の両方から流す（GitHub の定時実行は遅れや飛ばしがあるため）。
satnew.json の first＝見つけた時刻。アプリはここから24時間を NEW にする（rpo.json と同じ）。一度知らせた物は二度知らせない"""
import json, os
from datetime import datetime, timedelta, timezone
DEBUT, SATCAT = 'data/debut.json', 'data/satcat.json'
NEW, NEW_MD = 'data/satnew.json', '_new_satcat.md'
KEEP_DAYS = 3
FMT = '%Y-%m-%dT%H:%M:%SZ'
# 項目名は satcat.json と同じ（satcat.json より先に見つける事がある＝アプリはこの行をそのまま一覧に足す）。右は別名
KEYS = {'OBJECT_NAME': 'SATNAME', 'INTLDES': 'OBJECT_ID', 'OBJECT_TYPE': '', 'COUNTRY': '', 'LAUNCH': '', 'SITE': '', 'DECAY': '',
        'PERIOD': '', 'INCL': 'INCLINATION', 'APOGEE': '', 'PERIGEE': '', 'RCS': 'RCSVALUE'}


def load(p, k):
    return json.load(open(p, encoding='utf-8'))[k] if os.path.exists(p) else None


def note(known, debut, rows, now):
    """known＝前の控えの番号。debut＝番号→登録日（今回わかっている物）。rows＝カタログの行（先に書いた方を優先）"""
    stamp, old = now.strftime(FMT), load(NEW, 'items')
    by = {}
    for r in rows:
        by.setdefault(str(r.get('NORAD_CAT_ID') or ''), []).append(r)
    by.pop('', None)
    told = {x['NORAD_CAT_ID'] for x in old or []}
    fresh = []
    for n in by:
        if n in known or n in told:
            continue
        x = {'NORAD_CAT_ID': n}
        for k, alt in KEYS.items():
            x[k] = next((r[m] for r in by[n] for m in (k, alt) if r.get(m)), '')
        fresh.append(dict(x, DEBUT=debut.get(n, ''), first=stamp))
    fresh.sort(key=lambda x: -int(x['NORAD_CAT_ID']))
    lim = (now - timedelta(days=KEEP_DAYS)).strftime(FMT)
    # 登録日がまだ付いていない物は、朝の取得が何日か失敗しても残す（消すともう一度知らせてしまう）
    keep = [dict(x, DEBUT=x['DEBUT'] or debut.get(x['NORAD_CAT_ID'], '')) for x in old or []]
    keep = [x for x in keep if x['first'] >= lim or not x['DEBUT']]
    if fresh or old is None or keep != old:
        with open(NEW, 'w', encoding='utf-8') as f:
            json.dump({'updated_at': stamp, 'items': fresh + keep}, f, separators=(',', ':'), ensure_ascii=False)
    if fresh:
        with open(NEW_MD, 'w', encoding='utf-8') as f:
            f.write(mail(fresh))
    print('SATCAT の新着', len(fresh), '件')


def mail(items):
    """1行目＝件名、2行目から本文。打上げ（国際標識番号の頭）ごとにまとめる"""
    jp = {'PAYLOAD': '衛星', 'ROCKET BODY': 'ロケット', 'DEBRIS': 'デブリ'}
    nm = lambda x: x['OBJECT_NAME'] or x['INTLDES'] or x['NORAD_CAT_ID']
    # 件名には名前の付いた物を先に（OBJECT A などの仮の名前とロケットは後・同じ名前は1回）
    head = sorted(items, key=lambda x: (nm(x).startswith('OBJECT '), 'R/B' in nm(x), ' DEB' in nm(x), int(x['NORAD_CAT_ID'])))
    names = list(dict.fromkeys(nm(x) for x in head))
    grp = {}
    for x in items:
        grp.setdefault(x['INTLDES'][:8] or '番号なし', []).append(x)
    out = ['SATCATの新着 %d件：%s%s' % (len(items), '、'.join(names[:3]), ' ほか' if len(names) > 3 else '')]
    for g in sorted(grp, reverse=True):
        L = sorted(grp[g], key=lambda x: int(x['NORAD_CAT_ID']))
        out += ['', '### %s（%d件・打上げ %s・射場 %s）' % (g, len(L), L[0]['LAUNCH'] or '未記載', L[0]['SITE'] or '未記載')]
        out += ['- %s　%s（%s・%s・%s）' % (x['NORAD_CAT_ID'], nm(x), x['INTLDES'] or '番号なし', jp.get(x['OBJECT_TYPE'], '種別未定'), x['COUNTRY'] or '国籍未定') for x in L[:60]]
        if len(L) > 60:
            out.append('- ほか %d件' % (len(L) - 60))
    return '\n'.join(out)[:60000] + '\n'


if __name__ == '__main__':
    d = load(DEBUT, 'data')
    if not d:
        raise SystemExit('控え（debut.json）がありません')
    note(d, d, load(SATCAT, 'data'), datetime.now(timezone.utc))
