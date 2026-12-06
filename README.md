# news-image-20261206 — The World Today: Sunday 6 December 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/yylunpdo/news-image-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/yylunpdo/news-image-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

One image that sums up the world's news of Sunday 6 December 2026.
Everything in it is drawn by `main.py` — Python 3.13, standard
library only, no Pillow, no assets, no network calls at all.

## The image

An F-16 dives toward the sea at dawn near the Strait of Hormuz,
trailing smoke, while a drone boat races to the pilot's orange life
raft — the day's lead story, in dawn colours (purple sky, orange
horizon, dark teal sea).

Below the scene, a ticker carries the day's other eleven stories:

1. **F-16 down near Hormuz** — jet down, pilot rescued by drone boat
2. **Hasan executed by firing squad** — first US military execution since 1961
3. **China tunnel fire kills 26** — truck fire in a Fujian tunnel
4. **Houthis threaten Riyadh** — new threat to the Saudi capital
5. **Pakistan mine attack: 8 dead** — hostages killed at Reko Diq
6. **MI6: 600K Russian troops killed** — MI6's toll since the invasion
7. **Waltz is press secretary** — Trump names Mike Waltz from 1 January
8. **Cuba leaflet plane row** — Havana condemns a leaflet flight
9. **China space missile test** — satellite intercepts a missile
10. **AI crypto flaws found** — OpenAI and Anthropic flag internet crypto flaws
11. **Bitcoin below $41K** — halved in a month on AI-encryption fears
12. **Gaza camps flooded** — heavy rain floods tent camps

## How to run

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` — a 1024x1024 PNG, under 1 MiB. The program is
fully deterministic: two runs write byte-identical files.

## How it is drawn

`main.py` carries its own tiny graphics stack: an RGB canvas with
rectangles, lines, discs, ellipses and scanline polygon fills; a
hand-made 5x7 bitmap font; and a PNG encoder built on `zlib`
(filter none, fixed compression level). It reads nothing from disk
and uses nothing random, so the output bytes never change between
runs.
