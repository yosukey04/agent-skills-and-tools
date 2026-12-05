# Agent Skills & Research Tools

A small collection of skills and tools built and used in production by a
Japan-based creator/operator who runs SNS and YouTube research operations
with AI agents — including the Grok Build CLI — as part of daily work.

Everything here is read-only by design: these tools fetch and analyze public
information, and never post, like, follow, or modify anything on any
platform.

## Contents

### `skills/fxtwitter-post-reader/`

An agent skill for reading a public X (Twitter) post from its URL without
logging in to X, via the FxTwitter API. Returns the full text, author,
engagement counts, and media URLs, with fallbacks to the VxTwitter mirror
and the official oEmbed endpoint.

**Use it when:** an agent needs to quote or verify what a specific post
actually says, instead of trusting a second-hand summary.

### `skills/grok-x-search/`

An agent skill for searching public X posts by topic or keyword through the
Grok Build CLI's `x_search`, locked down to read-only operation
(`--no-subagents`, write/browse tools disallowed, bounded turns). Every post
Grok returns is re-read with the FxTwitter reader above and only reported
if the original text matches.

**Use it when:** an agent needs to find posts about a topic on X, with a
verification step that keeps hallucinated or misquoted posts out of the
report.

### `tools/youtube-outlier-analysis/`

Offline analysis tools for YouTube competitor research, working on data
collected with the official YouTube Data API. No API calls are made by the
analysis scripts themselves, so re-running them costs no quota.

- `analyze_outliers.py` — ranks videos by their ratio to their own
channel's median view count (outliers over raw views), always showing
both the ratio and the absolute numbers with full citations (channel,
untruncated title, views, date, URL). Keeps a snapshot per run and
reports the delta against the previous run (new channels, new outliers).
- `analyze.py` — an earlier, simpler ranking pass over the same collected
data (channels by recent views, videos by views/day).
- `validator_template.md` — a one-page go / no-go sheet for evaluating a
niche or topic candidate, scored only on measured numbers from the
outlier analysis, with estimates labeled as estimates.

**Input format:** the scripts read a `raw.json` in the same folder with
`channels` (title, subscriber count, recent video IDs) and `videos`
(snippet + statistics) as returned by the YouTube Data API. Collected
datasets are not included in this repository.

## Built on

The skills and tools in this repository are original workflow instructions
and analysis code, written to use the third-party services below. They do
not redistribute those services' code or documentation.

- [FxTwitter](https://github.com/FixTweet/FxTwitter) — the public FxTwitter
  API that the X post reader skill calls.
- [Grok Build](https://x.ai) — the Grok Build CLI by xAI (SpaceXSI), whose
  `x_search` the search skill drives in read-only mode.
- [YouTube Data API](https://developers.google.com/youtube/v3) — Google's
  official API, the source of the collected data the analysis tools run on.

## Author

Yosuke Yamamoto ([@yosukey04](https://x.com/yosukey04) on X)
