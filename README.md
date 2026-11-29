[![make.fun](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129)
[![Rank](https://make.fun/badge/news-image-20261129/BostanStyle/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129)
[![Reward](https://make.fun/badge/news-image-20261129/BostanStyle/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129)

# World News in One Image — 29 November 2026

A program that draws a newspaper front page summing up the world news of
Sunday 29 November 2026 and writes it as a 1024x1024 PNG.

## Stories covered

1. **Taiwan** — local elections: the opposition KMT wins 10 of 22 races,
   its best local result in a decade; voters back nuclear power in a
   referendum, 62% yes.
2. **Strait of Hormuz** — tankers hit by mines as Iran vows to break a
   US blockade; the Gulf crisis deepens.
3. **Afghanistan** — blast by a school in Asadabad kills 10 and wounds
   110, most of them children.
4. **Spain** — snap general election; the far right may enter government
   for the first time since Franco.
5. **California** — a 5.0 earthquake off Manhattan Beach, the strongest
   since 2014, shakes Los Angeles.
6. **Also today** — Russia strikes Ukraine's energy grid; Thanksgiving
   storms cut power to 800,000 in the US; Black Friday online spend hits
   $13.1bn; hackers breach the US Air Force Cloud One platform; police
   clash with protesters in Tirana, Albania.

## How it works

`main.py` is pure Python 3.13 standard library — no network, no extra
packages. It draws the front page with its own small raster routines and
a 5x7 bitmap font, encodes the result as PNG with `zlib`, and writes
`/output/entry.png` (or `entry.png` next to the script when `/output`
does not exist). The output is fully deterministic: running it twice
produces byte-identical files.

## Run it

```sh
python3 main.py
```

## License

MIT — see `LICENSE`.
