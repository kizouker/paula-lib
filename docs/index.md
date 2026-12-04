---
title: paula
---

<img class="hero" src="{{ '/assets/banner.svg' | relative_url }}" alt="paula: describe a style, play the feel, hear it in 8-bit">

**paula** stitches together the 1987 ProTracker 2 engine, Rust, an LLM and an Ableton Push 2. Describe a style in a small text language, play the feel on the Push, sing over it, and paula writes editable tracker patterns and plays them exactly like an Amiga: 8-bit samples on 4 channels (see [Credits](#credits)).

Listen to the song made with it: [Zouk love, 8 bits was enough](https://github.com/kizouker/paula-lib/tree/main/songs/zouk-love-8-bits-was-enough).

## Explore

<div class="explore">
  <a href="{{ '/sample-conversion/' | relative_url }}">
    <img src="{{ '/sample-conversion/figures/1_alias.png' | relative_url }}" alt="">
    <strong>8-bit sample conversion</strong>
    <span>From a modern recording to a ProTracker sample, with the math and figures.</span>
  </a>
  <a href="{{ '/sample-conversion/simulations.html' | relative_url }}">
    <img src="{{ '/sample-conversion/figures/2_quantize.png' | relative_url }}" alt="">
    <strong>Interactive simulations</strong>
    <span>Aliasing, dither and error moments, live in the browser.</span>
  </a>
  <a href="{{ '/sample-conversion/three-d/' | relative_url }}">
    <img src="{{ '/sample-conversion/figures/3_moments.png' | relative_url }}" alt="">
    <strong>Simulations in Rust</strong>
    <span>The same, compiled to WebAssembly with three-d.</span>
  </a>
</div>

## Specs

- [Vision](vision.html)
- [Non-functional requirements](non-functional-requirements.html)
- [UX requirements](ux-requirements.html)

Source: [github.com/kizouker/paula-lib](https://github.com/kizouker/paula-lib)

## Credits

paula is MIT licensed ([LICENSE](https://github.com/kizouker/paula-lib/blob/main/LICENSE)). The replayer is the ProTracker 2 clone by Olav "8bitbubsy" Sørensen ([pt2-clone](https://github.com/8bitbubsy/pt2-clone)), compiled unmodified under its BSD-3-Clause licence; all third-party licences are in [LICENSES.txt](https://github.com/kizouker/paula-lib/blob/main/LICENSES.txt). The starter samples are the author's own recordings.
