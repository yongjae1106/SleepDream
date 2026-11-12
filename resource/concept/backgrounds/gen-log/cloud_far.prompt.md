# Prompt

- **Model:** openai/gpt-image-2.5-sunburst
- **Provider:** openrouter (direct)
- **Reference images:** resource/concept/player/player_c.png, resource/concept/backgrounds/guide_3x1.png
- **Elapsed:** 17.9s

## Prompt Text

Pixel art far background layer for a 2D side-scrolling dream-dungeon game level called "Cloud Garden". Match the first attached reference sprite's pixel art style: colored outlines (selective outlining), lo-fi pastel palette, crisp hard square pixels, no anti-aliasing, no gradients (use hard color bands instead), no blur. The reference is only a style guide — do not draw the character. The second attached image is a blank canvas: use it only for the wide 3:1 aspect ratio, do not reproduce its grey color or border.

Scene: a soft daytime dream sky above the clouds. Pale periwinkle-to-lavender sky in a few hard horizontal bands, big puffy cream-white cumulus clouds of different sizes drifting at several depths, a few small floating grassy islands with tiny round trees far away, a faint crescent moon visible in the daytime sky, scattered tiny sparkle stars. Calm, sleepy, whimsical. Lower third of the image is a soft sea of clouds (this is where the game floor will cover it).

Layout: wide panoramic strip for horizontal parallax scrolling. No characters, no text, no UI, no borders, no foreground objects that block the view. The left and right edges must continue naturally so the strip can be tiled horizontally (similar sky color and cloud density at both edges).

Pixel size: small detailed pixels, like a 640x210 pixel art image scaled up evenly.
