# Snoozed by Paw, Still Screaming

[![make.fun](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/akdeaso/worst-alarm-cat/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/akdeaso/worst-alarm-cat/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

Entry for the [make.fun](https://make.fun) bounty
[World's Worst Alarm Clock: Wake the Cat](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3):
one caption-free funny image of a hopeless alarm clock failing to wake
an impossibly sleepy orange cat.

## The picture

A gigantic orange tabby sleeps on its back, drooling, one huge paw
pressed down on the tiny twin-bell alarm clock standing on its belly —
snoozed by paw, without ever opening an eye. The clock screams anyway:
both bells rattling, sweat flying, two springs already popped out onto
the bed. No text or numerals anywhere in the image.

## How it works

`main.py` (Python standard library only) first proves the shipped
`entry.jpg` is one complete JPEG: it walks the marker segments,
checks the single start-of-frame header (8-bit samples, 1-4
components, neither edge over 1024 pixels), requires at least one
scan, rejects trailing bytes after the end-of-image marker, and
enforces the 1 MiB size gate, with a plain-language error and exit
code 1 on any failure. It then writes the exact same bytes --
nothing is re-encoded -- to `$MAKEFUN_OUTPUT_DIR/entry.png`
(falling back to `/output/entry.png` when the variable is unset or
blank) via a temporary file renamed into place, so the output is
never half-written. The output is deterministic: every run writes
the same bytes.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
ls -l /tmp/out/entry.png
```
