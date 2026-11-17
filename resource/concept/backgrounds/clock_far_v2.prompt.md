# Prompt

- **Model:** openai/gpt-image-2.5-sunburst
- **Provider:** openrouter (direct)
- **Reference images:** resource/concept/player/player_c.png, resource/concept/backgrounds/guide_16x9.png
- **Elapsed:** 23.9s

## Prompt Text

High-resolution pixel art far background layer for a 2D side-scrolling dream-dungeon level called "Clock Tower Corridor". Native pixel art resolution 640x360: the whole image is a 640 x 360 pixel artwork scaled up evenly, every art pixel is one small uniform square block of a single flat color, all blocks the same size, aligned to one grid. Use tiny, fine pixels with lots of small 1-pixel details, like a detailed 16-bit game background — NOT chunky big blocks, no shape drawn with blocks larger than one art pixel. Crisp hard square pixels, no anti-aliasing, no blur, no smooth gradients (hard color bands only). Colored outlines (selective outlining), lo-fi pastel palette like the first attached reference sprite (style guide only, do not draw the character). The second attached image is a blank canvas: use it only for the 16:9 aspect ratio.

Scene: a dusky violet-mauve sky with soft pink clouds; far away, a skyline of many slender gothic clock towers and spires with glowing clock faces, huge pale clock faces and bronze gear silhouettes floating in the sky at different depths, tiny bridges between towers, drifting dust motes. No foreground architecture, no columns or arches in front — everything is distant.

Scale: everything is far away and small — the playable character is only about 1/6 of the image height, so distant objects (islands, towers, furniture, trees) should be small with fine detail.

Layout: background strip for horizontal parallax scrolling. No characters, no text, no UI, no borders. Left and right edges continue naturally so the image can be tiled horizontally. The bottom fifth is calm and low-contrast (ground tiles will cover it).
