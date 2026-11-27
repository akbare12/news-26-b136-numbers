# THE WORLD IN ONE DAY — Thursday 26 November 2026

[![news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/akbare12/news-26-b136-numbers/rank.svg)](https://make.fun/bounty/news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/akbare12/news-26-b136-numbers/reward.svg)](https://make.fun/bounty/news-image-20261126)

One image summing up world news on **Thursday 26 November 2026** — 50 stories
across 10 regions, in layout V132: masthead, DATE CHECK strip, the ALSO band
first (37 more stories in three columns), then the hero trio (Macy's 100th
Thanksgiving parade postponed, the IRGC tanker-mines claim in the Strait of
Hormuz, and the global market rebound after Trump's tariff salvo), ten
numbered cards, a world map with 12 numbered pins and a PIN INDEX, a
timeline strip, and a sources footer.

## The three heroes

1. **Macy's 100th Thanksgiving parade postponed** — the first weather
   postponement ever; gusts hit 60 mph and the parade moves to Saturday
   28 November at 08:30 ET. [C]
2. **IRGC claims 2 tankers hit by mines in the Strait of Hormuz** — a
   supertanker said to carry 2M barrels; Brent already at $93.8. [CL]
3. **Trump tariffs: markets rebound** — STOXX +1.6% as the new duties are
   judged milder than feared; 14 partners named. [C]

Every card and every ALSO item carries a literal tag: `[C]` confirmed,
`[R]` reported, `[CL]` claim. Items dated 25 November are tagged `[CL]`
and say "25 Nov" explicitly. The DATE CHECK strip lists seven stories
deliberately excluded because they are not 26 November news (COP31 failed
22 Nov, Shenzhou-24 launched 25 Nov, the Cairo tanker, the Cartagena
hostages, the Australia–Solomon pact, the UK energy rise, the Huawei
verdict).

## How it is built

- `gen.py` (Pillow) renders `entry.png` at build time, 1024x1024, under
  the 1 MiB cap. It measures every string with the real font before
  drawing, keeps every word when wrapping, and asserts the result: no
  text on artwork, no dot covering a map label letter, no land outside
  the map panel, no text outside its parent box, timeline labels with
  no overlap.
- `main.py` is standard-library only: it copies `entry.png` into
  `MAKEFUN_OUTPUT_DIR` (or `out/`). The grader runs with no third-party
  packages, so `main.py` must not import PIL or numpy. It also refuses
  to deliver an image over the 1 MiB cap, exiting non-zero instead.

## Verification

Render, then simulate the grader in a clean virtualenv with no Pillow:

```sh
python3 gen.py
python3 -m venv /tmp/venv-b136 --without-pip
/tmp/venv-b136/bin/python main.py   # with MAKEFUN_OUTPUT_DIR set
```

The copy must exit 0 and its sha256 must match `entry.png` in this repo.
Layout V132 is new for this loop: the ALSO band sits directly under the
DATE CHECK strip, above the heroes — no earlier entry puts ALSO first.
