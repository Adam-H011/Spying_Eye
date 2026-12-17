# Spying Eye · Theme gallery

These are fixed, centered frames from the same renderer that draws in the terminal. The dark canvas belongs to the gallery. The app sets foreground colors only.

![Compact 35 by 11 comparison](gallery.png)

[Watch Observer, Sharingan and Cybernetic respond to a synthetic beat](pulse.webm). The stills below and above show their resting shapes.

## Try each eye

Use the installed command below or replace `spying-eye` with `python3 eye.py`. Append `--large` for a 69×21 preview. Full size needs a wide terminal. Press Q after each preview.

| Collection | Eye | Detail | Preview |
| --- | --- | --- | --- |
| Classic | Observer | Original ice-blue ASCII shading | `spying-eye preview --theme observer` |
| Classic | Predator | Amber fibres and a narrow slit | `spying-eye preview --theme predator` |
| Classic | Void | A violet accretion ring | `spying-eye preview --theme void` |
| Classic | Phantom | Soft opal haze and a fading iris | `spying-eye preview --theme phantom` |
| Sci-Fi | Cybernetic | Segmented aperture and scanning reticle | `spying-eye preview --theme cybernetic` |
| Sci-Fi | Glitch | Brief chromatic tracking errors | `spying-eye preview --theme glitch` |
| Sci-Fi | Retro | Phosphor green scanlines | `spying-eye preview --theme retro` |
| Anime / Naruto / Sharingan | 1 tomoe | Red iris with rotating comma marks | `spying-eye preview --theme sharingan-1` |
| Anime / Naruto / Sharingan | 2 tomoe | Red iris with rotating comma marks | `spying-eye preview --theme sharingan-2` |
| Anime / Naruto / Sharingan | 3 tomoe | Red iris with rotating comma marks | `spying-eye preview --theme sharingan` |
| Anime / Naruto | Rinnegan | Concentric ripples in lavender | `spying-eye preview --theme rinnegan` |
| Anime / Naruto | Byakugan | Pale pupil-less iris and veins | `spying-eye preview --theme byakugan` |
| Anime / Tokyo Ghoul | Kakugan | Crimson filaments in a dark sclera | `spying-eye preview --theme kakugan` |
| Anime / Star Eyes | Dark Star | Original six-ray silhouette with violet highlights | `spying-eye preview --theme dark-star` |

## Fine detail

![69 by 21 comparison](detail.png)

At 35×11 a curved stroke can fall between rows. The tomoe use multiple samples per cell in Auto and High quality. The lavender ripple pattern increases spacing at small sizes. Zoom in on the large gallery to compare the hooks, ring contours and pale iris. The compact versions can lose detail as the iris turns or approaches the lid.

These unofficial studies use standalone motifs. The comma count, concentric lines and pale iris were compared with illustrations including the [three-tomoe](https://commons.wikimedia.org/wiki/File:Sharingan_triple.svg), [Rinnegan](https://commons.wikimedia.org/wiki/File:Rinnegan.svg) and [Byakugan](https://commons.wikimedia.org/wiki/File:Byakugan.svg) community diagrams. Community diagrams are secondary references. The motion, timing, veins, shimmer and palette adjustments are artistic choices for the terminal. Exact character likeness and production color values have not been verified.

## Adding a theme

1. Write a pure material function in `spying_eye/patterns.py`. Its coordinates are relative to the moving iris. Radius 1 is the iris edge. Angle is in radians. The fixed per-cell noise value `n` avoids flicker.
2. Add the following style of entry to the list in `registry.populate()`. The menu and command line use the same stable key. Choose a new one for every variant.
3. Run the renderer tests, compare motion at different FPS values and regenerate the galleries. Check that the eye still reads clearly with effects off. Keep all distributed code and art original or document permission.

```python
# patterns.py
def orbit(r, a, x, y, n, f, s):
    if r > 1:
        return 3, 0.55 + 0.25 * n
    if r < s.pupil * f.pupil:
        return 4, 1
    ray = cos(14 * (a - f.rotation) + 6 * r)
    return (2 if r < 0.6 else 1), 0.72 + 0.23 * ray

# Entry in registry.populate()
Theme("orbit", "Orbit", ("Classic",), "Spiral fibres", "48e3b6",
      p.orbit, lid="round", rotation=0.14),
```

Return a pigment index and brightness from 0 to 1. Pigments 0–7 are shadow, base, pale tint, white, ink, steel, red and cyan. Adjust the density ramp, aperture, radius, blink time, pupil, tracking, drift and shutter via the Theme fields. Set an effect name to receive elapsed effect time in `f.time`. Use `f.rotation` for rotation so its switch works independently. The optional finishing pass can change glyph direction and brightness. Settings are data only and never load user scripts.
