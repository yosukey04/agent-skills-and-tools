#!/usr/bin/env python3
"""TubeLab設計を公式API実測に移植した分析スクリプト（オフライン・API呼び出しゼロ）

取り入れた設計（TubeLab youtube-research-skills の Design Principles）:
1. Outlier over raw views  再生数の絶対値ではなく、そのチャンネルの中央値比で並べる。両方を表示する。
2. Cited outputs           全行に チャンネル・タイトル原文（切り捨てない）・再生数・中央値比・日付・URL。
3. Recency first           対象窓を明示する。広げるときは一段ずつ、出力ヘッダに窓を書く。
4. Estimates are estimates このスクリプトは推定を出さない。全て公式API実測値。推定を足す場合は別欄で幅表示。
5. Quota-aware             分析は raw.json の再計算のみで、APIクォータを消費しない。
6. Watchlist delta         実行ごとに snapshot を保存し、前回との差分（新規チャンネル／新規アウトライヤー）を出す。

使い方: python3 analyze_outliers.py [--days 35] [--min-views 1000] [--top 30]
入力:   同じフォルダの raw.json（collect.py が公式 YouTube Data API で収集したもの）
出力:   outliers_<最新動画日>.md と snapshot_outliers.json
"""
import argparse, hashlib, json, statistics, sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=35, help='対象窓（日）。広げる場合は一段ずつ')
    ap.add_argument('--min-views', type=int, default=1000, help='ノイズ除去の下限再生数')
    ap.add_argument('--min-age-days', type=int, default=3, help='公開からこの日数未満は比が暴れるので除外')
    ap.add_argument('--top', type=int, default=30)
    args = ap.parse_args()

    raw_path = HERE / 'raw.json'
    d = json.loads(raw_path.read_text())
    raw_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()[:12]

    videos = []
    channels = {}
    for cid, ch in d['channels'].items():
        vs = []
        for vid in ch['recentVideoIds']:
            v = d['videos'].get(vid)
            if not v:
                continue
            views = int(v['statistics'].get('viewCount', 0))
            pub = datetime.fromisoformat(v['snippet']['publishedAt'].replace('Z', '+00:00'))
            vs.append({'vid': vid, 'title': v['snippet']['title'], 'views': views, 'pub': pub})
        if not vs:
            continue
        median = statistics.median([x['views'] for x in vs])
        channels[cid] = {**ch, 'median': median, 'recentN': len(vs)}
        for x in vs:
            x['cid'] = cid
            x['chan'] = ch['title']
            x['ratio'] = (x['views'] / median) if median else 0.0
            videos.append(x)

    if not videos:
        print('no videos', file=sys.stderr); return 1
    latest = max(x['pub'] for x in videos)
    window_start = latest.timestamp() - args.days * 86400
    # 年齢は収集時点の代理として最新動画日からの経過で判定する（公開直後は比が暴れる）
    in_window = [x for x in videos if x['pub'].timestamp() >= window_start
                 and (latest - x['pub']).days >= args.min_age_days]
    outliers = [x for x in in_window if x['views'] >= args.min_views and x['ratio'] >= 2.0]
    outliers.sort(key=lambda x: -x['ratio'])
    top_raw = sorted(in_window, key=lambda x: -x['views'])[:10]

    date_label = latest.strftime('%Y-%m-%d')
    lines = []
    lines.append(f'# アウトライヤー分析（公式API実測・TubeLab設計移植） {date_label}')
    lines.append('')
    lines.append(f'- データ: YouTube Data API（公式）で収集した raw.json（sha {raw_hash}）、チャンネル {len(channels)} 件・動画 {len(videos)} 本')
    lines.append(f'- 対象窓: 直近 {args.days} 日（{datetime.fromtimestamp(window_start, timezone.utc).strftime("%Y-%m-%d")} 以降）。広げる場合は一段ずつ広げ、この行を書き換える')
    lines.append(f'- アウトライヤー定義: 再生数 {args.min_views:,} 以上 かつ チャンネル中央値の 2.0 倍以上。並びは中央値比の降順')
    lines.append('- 推定値: なし（全て実測）。RPM・収益などを足す場合は推定として幅で別記すること')
    lines.append('')
    lines.append(f'## アウトライヤー動画 上位{args.top}')
    lines.append('')
    for i, x in enumerate(outliers[:args.top], 1):
        lines.append(f"{i}. **{x['ratio']:.1f}倍** | {x['views']:,}再生（チャンネル中央値 {channels[x['cid']]['median']:,.0f}） | {x['pub'].strftime('%Y-%m-%d')}")
        lines.append(f"   「{x['title']}」 — {x['chan']}")
        lines.append(f"   https://www.youtube.com/watch?v={x['vid']} / チャンネル https://www.youtube.com/channel/{x['cid']}")
    lines.append('')
    lines.append('## 実用アウトライヤー（再生数10,000以上 かつ 5.0倍以上・比の降順 上位30）')
    lines.append('')
    lines.append('中央値が小さいチャンネルでは比が数千倍まで暴れるため、意思決定にはこちらを主として使う。')
    lines.append('')
    practical = [x for x in outliers if x['views'] >= 10000 and x['ratio'] >= 5.0]
    for i, x in enumerate(practical[:args.top], 1):
        lines.append(f"{i}. **{x['ratio']:.1f}倍** | {x['views']:,}再生（チャンネル中央値 {channels[x['cid']]['median']:,.0f}） | {x['pub'].strftime('%Y-%m-%d')}")
        lines.append(f"   「{x['title']}」 — {x['chan']}")
        lines.append(f"   https://www.youtube.com/watch?v={x['vid']} / チャンネル https://www.youtube.com/channel/{x['cid']}")
    lines.append('')
    lines.append('## 参考: 再生数そのものの上位10（比なしでは判断しないための対照）')
    lines.append('')
    for i, x in enumerate(top_raw, 1):
        lines.append(f"{i}. {x['views']:,}再生 | 中央値比 {x['ratio']:.1f}倍 | {x['pub'].strftime('%Y-%m-%d')} 「{x['title']}」 — {x['chan']} https://www.youtube.com/watch?v={x['vid']}")
    lines.append('')
    lines.append('## チャンネル別サマリ（最大比の降順・上位20）')
    lines.append('')
    chan_rows = []
    for cid, ch in channels.items():
        own = [x for x in in_window if x['cid'] == cid]
        if not own:
            continue
        best = max(own, key=lambda x: x['ratio'])
        chan_rows.append((best['ratio'], cid, ch, best))
    for ratio, cid, ch, best in sorted(chan_rows, key=lambda r: -r[0])[:20]:
        lines.append(f"- {ch['title']} | 登録 {ch['subs']:,} | 直近 {ch['recentN']}本・中央値 {ch['median']:,.0f} | 最大比 {ratio:.1f}倍 「{best['title']}」 https://www.youtube.com/watch?v={best['vid']}")
    lines.append('')

    # --- watchlist delta ---
    snap_path = HERE / 'snapshot_outliers.json'
    snap = {'raw_hash': raw_hash, 'date': date_label,
            'channels': sorted(channels.keys()),
            'outlier_vids': sorted(x['vid'] for x in outliers)}
    lines.append('## 前回スナップショットとの差分（watchlist delta）')
    lines.append('')
    if snap_path.exists():
        prev = json.loads(snap_path.read_text())
        if prev.get('raw_hash') == raw_hash:
            lines.append('- 同じデータでの再実行のため差分なし（ベースライン保存済み）。次回 collect.py で新しい raw.json を取ると、ここに新規チャンネルと新規アウトライヤーが出る。')
        else:
            new_ch = [c for c in snap['channels'] if c not in prev.get('channels', [])]
            new_out = [v for v in snap['outlier_vids'] if v not in prev.get('outlier_vids', [])]
            lines.append(f'- 新規チャンネル: {len(new_ch)} 件 / 新規アウトライヤー動画: {len(new_out)} 件')
            by_vid = {x['vid']: x for x in outliers}
            for vid in new_out[:20]:
                x = by_vid.get(vid)
                if x:
                    lines.append(f"  - 新規 {x['ratio']:.1f}倍 「{x['title']}」 — {x['chan']} https://www.youtube.com/watch?v={vid}")
    else:
        lines.append('- 初回実行。今回分をベースラインとして snapshot_outliers.json に保存した。')
    lines.append('')

    out_path = HERE / f'outliers_{date_label}.md'
    out_path.write_text('\n'.join(lines))
    snap_path.write_text(json.dumps(snap, ensure_ascii=False, indent=1))
    print(f'wrote {out_path}  outliers={len(outliers)} channels={len(channels)} videos={len(videos)}')
    for x in outliers[:5]:
        print(f"  {x['ratio']:.1f}x {x['views']:,} 「{x['title'][:60]}」 — {x['chan']}")
    return 0

if __name__ == '__main__':
    sys.exit(main())
