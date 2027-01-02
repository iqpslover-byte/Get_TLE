# 日本の情報収集衛星（IGS）の軌道データ → data/tle_obs.json
# ・Space-Track は IGS の TLE を公開しない（gp に1件も無い・2027-01-02 に番号指定で確認）。アマチュア観測から
#   Mike McCants 氏が作って配布している classfd.zip（観測が入るたびに更新）から、軌道上の IGS の分だけを取り出す。
# ・対象＝satcat.json で COUNTRY が JPN・名前が IGS で始まる・落下していない機（新しい機も自動で入る）。
# ・tle_recent.json には混ぜない＝アプリの🔄が tle_recent.json を Space-Track の分だけで書き直すため、混ぜると消える。
# ・元期は数日前〜数百日前とばらつく。アプリは EPOCH を画面に出す。
# ・取れない・中身がおかしい時は前回のファイルを残す。配布元に変更が無い時（304）も何もしない。
import io
import json
import os
import sys
import zipfile
from datetime import datetime, timedelta, timezone

import requests

URL = 'https://www.mmccants.org/tles/classfd.zip'
OUT = 'data/tle_obs.json'


def ok(line):
    """TLE の1行の検査数字が合うか"""
    if len(line) < 69:
        return False
    s = sum(int(c) if c.isdigit() else c == '-' for c in line[:68])
    return line[68].isdigit() and s % 10 == int(line[68])


def main():
    sats = {str(r['NORAD_CAT_ID']): r for r in json.load(open('data/satcat.json', encoding='utf-8'))['data']
            if r.get('COUNTRY') == 'JPN' and str(r.get('OBJECT_NAME', '')).startswith('IGS') and not r.get('DECAY')}
    if not sats:
        sys.exit('対象の機が0機')
    try:
        old = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        old = {}
    head = {'If-Modified-Since': old['last_modified']} if old.get('last_modified') and old.get('ids') == sorted(sats) else {}
    r = requests.get(URL, headers=head, timeout=60)
    if r.status_code == 304:
        print('配布元に変更なし')
        return
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = next(n for n in z.namelist() if n.lower().endswith(('.tle', '.txt')))
    L = [x.rstrip() for x in z.read(name).decode('latin-1').splitlines()]
    best = {}
    for a, b in zip(L, L[1:]):
        n = a[2:7].strip().lstrip('0')
        if not (a.startswith('1 ') and b.startswith('2 ') and n in sats and b[2:7] == a[2:7] and ok(a) and ok(b)):
            continue
        y = int(a[18:20])
        t = datetime(2000 + y if y < 57 else 1900 + y, 1, 1, tzinfo=timezone.utc) + timedelta(days=float(a[20:32]) - 1)
        if n not in best or t > best[n][0]:
            best[n] = (t, a, b)
    if not best:
        sys.exit('対象の機の TLE が1つも読めない（前回のファイルを残す）')
    data = [{'NORAD_CAT_ID': n, 'OBJECT_NAME': sats[n]['OBJECT_NAME'], 'OBJECT_ID': sats[n]['INTLDES'],
             'EPOCH': t.strftime('%Y-%m-%dT%H:%M:%S'), 'TLE_LINE1': a, 'TLE_LINE2': b}
            for n, (t, a, b) in sorted(best.items(), key=lambda x: int(x[0]))]
    json.dump({'updated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'source': 'Mike McCants ' + URL,
               'last_modified': r.headers.get('Last-Modified', ''), 'ids': sorted(sats), 'count': len(data), 'data': data},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'✓ {len(data)}/{len(sats)} 機', '無い：' + ','.join(sorted(set(sats) - set(best))) if len(best) < len(sats) else '')


if __name__ == '__main__':
    os.makedirs('data', exist_ok=True)
    main()
