# Brick
[![Listed on Omarchy Theme Marketplace](https://themes.omarchy.org/badge-logo.svg)](https://themes.omarchy.org/themes/brick)

An Omarchy 4.6 theme based on old phone and calculator LCDs: olive glass, dark ink, nothing else.

![preview.png](preview.png)

- Body text is about 8:1 on the glass; comments and every syntax colour stay above 4.5:1.
- The palette is one hue in lightness steps. Menu and launcher selections are inverted bars.
- Four wallpapers (signal, snake, message, ringtone) on a 128x72 dot grid with a slow LCD response.
  Each has a 6 s power-on intro and a seamless loop (12 to 20 s).
- Loops play on AC power with animations on; otherwise the still shows.

## Install

```
omarchy theme install https://github.com/berrimi/omarchy-brick-theme
```

Wallpapers are rebuilt with `python3 tools/render.py` (numpy, pillow, ffmpeg).
