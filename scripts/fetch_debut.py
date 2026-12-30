# -*- coding: utf-8 -*-
"""カタログ登録日（Space-Track の satcat_debut の DEBUT・UTC）→ data/debut.json。OP's LAB Maps の衛星カタログの列用。
この種類の問い合わせは1日1回（17:00 UTC 以降）まで。GitHub の定時実行は遅れや飛ばしがある＝fetch-debut.yml と fetch-tle.yml の
両方から --if-due で流し、その日の分をまだ取っていない時だけ取る（取りに行った時刻は data/debut_try.json・失敗も1回と数える）。
中身＝{updated_at, count, data:{NORAD番号: "YYYY-MM-DD HH:MM:SS"}}。古い物体の値は後から埋めた物がある（再突入日と同じ・打上げより前など）＝そのまま出す"""
import json, os, sys
from datetime import datetime, timedelta, timezone
OUT, TRY = 'data/debut.json', 'data/debut_try.json'
FMT = '%Y-%m-%dT%H:%M:%SZ'
DUE_H = 21     # 登録は 17:00〜20:45 UTC ごろに載る＝21:00 UTC（日本時間 6:00）で日を区切る
GAP_H = 12     # 前の回が遅れて区切りの直前になった時に、すぐ次を取らない
URL = 'https://www.space-track.org/basicspacedata/query/class/satcat_debut/orderby/DEBUT%20asc/format/json'


def due(now, last):
    """last＝前に取りに行った時刻（無ければ None）"""
    if last is None:
        return True
    cut = now.replace(hour=DUE_H, minute=0, second=0, microsecond=0)
    if cut > now:
        cut -= timedelta(days=1)
    return last < cut and now - last >= timedelta(hours=GAP_H)


def last_try():
    t = [json.load(open(p, encoding='utf-8'))[k] for p, k in ((OUT, 'updated_at'), (TRY, 'at')) if os.path.exists(p)]
    return max(datetime.strptime(x, FMT).replace(tzinfo=timezone.utc) for x in t) if t else None


def build(rows):
    d = {str(r['NORAD_CAT_ID']): r['DEBUT'] for r in rows if r.get('NORAD_CAT_ID') and r.get('DEBUT')}
    return dict(sorted(d.items(), key=lambda x: int(x[0])))


def save(d, rows=()):
    # 途中で切れた応答などで減った時は、前の控えを残す
    old = 0
    if os.path.exists(OUT):
        old = json.load(open(OUT, encoding='utf-8')).get('count', 0)
    if len(d) < max(60000, old * .99):
        sys.exit('件数が少なすぎます：%d（前は %d）＝書き換えません' % (len(d), old))
    if old:   # 前の控えに無い番号＝新着（控えを書き換える前に比べる）
        import satcat_new as N
        N.note(N.load(OUT, 'data'), d, [r for r in rows if str(r.get('NORAD_CAT_ID')) in d] + (N.load(N.SATCAT, 'data') or []), datetime.now(timezone.utc))
    os.makedirs('data', exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'updated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'count': len(d), 'data': d}, f, separators=(',', ':'))
    print('登録日', len(d), '件・いちばん新しい登録', max(d.values()))


def main():
    now = datetime.now(timezone.utc)
    if '--if-due' in sys.argv and not due(now, last_try()):
        print('登録日：今日の分は取得済み（%s）' % last_try())
        return
    import requests
    s = requests.Session()
    s.post('https://www.space-track.org/ajaxauth/login', data={'identity': os.environ['SPACETRACK_USERNAME'], 'password': os.environ['SPACETRACK_PASSWORD']}, timeout=60)
    with open(TRY, 'w', encoding='utf-8') as f:
        json.dump({'at': now.strftime(FMT)}, f)
    r = s.get(URL, timeout=240)
    r.raise_for_status()
    rows = r.json()
    if not isinstance(rows, list) or not rows or 'DEBUT' not in rows[0]:
        sys.exit('思った形の応答ではありません：' + str(rows)[:200])
    save(build(rows), rows)


if __name__ == '__main__':
    main()
