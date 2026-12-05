import json, statistics, re
from pathlib import Path

HERE = Path(__file__).parent
from datetime import datetime, timezone

d = json.load(open(HERE / 'raw.json'))
now = datetime(2026, 11, 28, tzinfo=timezone.utc)

def dur(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    if not m: return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h*3600 + mi*60 + s

rows = []
allv = []
for cid, ch in d['channels'].items():
    vs = []
    for vid in ch['recentVideoIds']:
        v = d['videos'].get(vid)
        if not v: continue
        st = v['statistics']; sn = v['snippet']
        pub = datetime.fromisoformat(sn['publishedAt'].replace('Z', '+00:00'))
        views = int(st.get('viewCount', 0))
        days = max(1, (now - pub).days)
        rec = {'vid': vid, 'title': sn['title'], 'views': views, 'likes': int(st.get('likeCount', 0)),
               'comments': int(st.get('commentCount', 0)), 'dur': dur(v['contentDetails'].get('duration','PT0S')),
               'pub': sn['publishedAt'][:10], 'vpd': views / days, 'chan': ch['title'], 'cid': cid}
        vs.append(rec); allv.append(rec)
    if not vs: continue
    views_list = [v['views'] for v in vs]
    rows.append({'cid': cid, 'title': ch['title'], 'created': ch['publishedAt'][:10],
                 'subs': ch['subs'], 'totalViews': ch['totalViews'], 'totalVideos': ch['totalVideos'],
                 'recentN': len(vs), 'recentViews': sum(views_list),
                 'median': int(statistics.median(views_list)), 'max': max(views_list),
                 'avgDur': int(statistics.mean([v['dur'] for v in vs])) // 60,
                 'best': max(vs, key=lambda x: x['views'])})

rows.sort(key=lambda r: -r['recentViews'])
print('=== TOP20 channels by views in last ~35 days ===')
for i, r in enumerate(rows[:20], 1):
    print(f"{i}. {r['title']} | 開設 {r['created']} | 登録 {r['subs']:,} | 総再生 {r['totalViews']:,} | 総本数 {r['totalVideos']:,} | 直近35日 {r['recentN']}本・{r['recentViews']:,}再生・中央値 {r['median']:,}・平均尺 {r['avgDur']}分")
    print(f"   best: {r['best']['views']:,}再生 「{r['best']['title'][:70]}」 ({r['best']['pub']}, {r['best']['dur']//60}分)")

print()
print('=== TOP25 videos by views/day (min 7 days old) ===')
aged = [v for v in allv if (now - datetime.fromisoformat(v['pub'] + 'T00:00:00+00:00')).days >= 7]
for v in sorted(aged, key=lambda x: -x['vpd'])[:25]:
    print(f"{v['views']:,}再生 ({v['vpd']:,.0f}/日) 「{v['title'][:70]}」 - {v['chan']} ({v['pub']}, {v['dur']//60}分, 👍{v['likes']:,})")

print()
print('=== TOP15 videos by total views ===')
for v in sorted(allv, key=lambda x: -x['views'])[:15]:
    print(f"{v['views']:,}再生 「{v['title'][:70]}」 - {v['chan']} ({v['pub']}, {v['dur']//60}分)")

print()
print('=== New channels (created 2025+) in top40 ===')
for r in rows[:40]:
    if r['created'] >= '2025-01-01':
        print(f"{r['title']} | 開設 {r['created']} | 登録 {r['subs']:,} | 直近 {r['recentN']}本・{r['recentViews']:,}再生・中央値 {r['median']:,}")

import collections
print()
print('total active channels:', len(rows), '| total recent videos:', len(allv))
json.dump(rows, open(HERE / 'channels_ranked.json', 'w'), ensure_ascii=False, default=str)
