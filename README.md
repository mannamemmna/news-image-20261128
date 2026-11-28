[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/mannamemmna/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![reward](https://make.fun/badge/news-image-20261128/mannamemmna/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

# The World Dispatch — Saturday 28 November 2026

One program-generated front page that sums the day's world news in a single
1024×1024 PNG. No photograph, no stock art, no font image, no model call: every
mark on the page is a Pillow primitive placed by `generator.py`, and
`main.ts` hands the finished page to the competition's output directory after
proving it is a real PNG inside the caps.

## What is on the page

| Band | Content |
| --- | --- |
| Masthead + date band | `THE WORLD DISPATCH`, edition line, and the date **SATURDAY 28 NOVEMBER 2026** as the largest line on the sheet |
| Day check ribbon | filed 24–28 November 2026; the hero, the 15-item wire and both sidebars were filed Friday the 27th or Saturday the 28th |
| Hero | US CENTCOM aircraft disable a blockade runner leaving Bandar Abbas; Iran's navy commander says breaking the blockade "is underway" |
| Claims legend | six attributed positions: US, Iran, Italy, Kuwait, Saudi, oil market |
| Schematic | drawn Strait of Hormuz / Gulf of Oman: shorelines, the narrows, claimed mines off Bandar Abbas, the blockade line across the mouth, the struck vessel, redirected traffic turning back — labelled, "not to scale" |
| Right rail | Spain votes tomorrow · Kyiv's Black Sea ceasefire offer · Wellington's hung parliament |
| The wire | 15 stamped entries, hour by hour, Fri 27 Nov 19:20Z → Sat 28 Nov 01:00Z |
| Four columns | Americas · Europe · Middle East & Africa · Asia-Pacific (20 further stories) |
| Markets strip | Friday's holiday-shortened close: S&P 500, Dow, Nasdaq, Russell 2K, Brent, gold, bitcoin, US 10-year |
| In brief | 10 one-line stories, and the source line beneath |

49 stories, 9 regions, 6 continents, all of them filed 26–28 November 2026.

## How it is made

`generator.py` draws the page. It is deterministic by construction — no clock,
no RNG, no network, no file reads — so the same copy always yields the same
bytes. It also refuses to finish on a bad layout: a geometry guard records any
mark that leaves the page, any band that overlaps another, any line of text
that escapes its column, and any paragraph that would silently lose a line to
a length cap. The render exits nonzero on the first such defect instead of
shipping a clipped page.

```sh
python3 generator.py entry.png          # draw the front page
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

`main.ts` is Node 22 with the standard library only (`node:fs`, `node:path`).
It reads `entry.png` beside the script, checks the eight-byte PNG signature,
the 1,048,576-byte cap, the IHDR sides against the 1024px cap, and that the
file ends on an IEND chunk — then copies it to `MAKEFUN_OUTPUT_DIR` (default
`/output`). Each of those four checks was exercised with a bad file: a text
file, a 1200×1200 page and a truncated page all exit 1 with a named reason
rather than publishing something the judge cannot open.

## Layout

The page is set as a dark broadsheet: a serif masthead and hero headline over
a sans body, a monospace wire, hairline column rules, and one colour per
attributed party. Text sizes are chosen for how the page is actually read —
the date, masthead and hero headline carry at thumbnail size, the columns and
the strip carry the detail when the page is opened.

## License

MIT — see [LICENSE](LICENSE).
