# Prompt

- **Model:** openai/gpt-image-2.5-sunburst
- **Provider:** openrouter (direct)
- **Reference images:** resource/concept/player/player_c.png, resource/sprites/player/run/references/layout-guides/run.png, resource/sprites/player/run/raw_prev/run.png, resource/sprites/player/run/references/grid_ref.png
- **Elapsed:** 27.0s

## Prompt Text

Create a single horizontal sprite strip for the game character `sleepdream_player` in the state `run`.

If this is a pre-idle/simple run, the attached base image may be used as the canonical character design. In direction-anchor mode, do not use base images for final action rows; accepted idle/direction anchors own row identity. Use the attached accepted idle/direction anchor as the canonical character design for this row. If a state anchor is attached for a non-locomotion state, treat it as approved state vocabulary only. Use the attached layout guide image only for frame count, slot spacing, centering, and safe padding. If an additional generated row strip is attached, use it only as a motion reference, never as a replacement identity source. Do not simply copy the still reference pose. Generate distinct animation poses that create a readable cycle or action.

Character: small sleepy child hero in light-blue striped pajamas, yellow nightcap with white pom-pom, bare feet, droopy sleepy eyes, white pillow as weapon.
Style contract: pixel art, colored outlines (selective outlining), lo-fi pastel palette, side-view 2D platformer sprite.

Use this prompt as an authoritative sprite-production spec.

Animation action: side-view run cycle with clear alternating legs, pillow tucked under arm, nightcap bouncing.

Anchor lock:
- Accepted idle/direction anchors own character identity, outfit details, colors, face design, asymmetric markings, and side-specific accessories for final action rows.
- Base character images and original character sheets are pre-idle sources only. Do not reinterpret or reintroduce base-character details inside a direction-anchor action row.
- This row owns motion only. Spend the variation budget on limb contacts, arm counter-swing, body height, torso lean, head bob, hair bounce, and loop continuity.
- Do not redesign or reinterpret identity details while animating. Keep face, hair shape, markings, palette, outline weight, body proportions, outfit, props, and silhouette copied from the approved anchors.
- Preserve side-specific features exactly as the approved anchors show them. Do not solve hairpin side, earring side, logos, handed props, scars, one-sided markings, asymmetric clothing, or lighting cues from scratch inside the row.
- When generating a paired left/right row, use the paired row reference only for timing, scale, and animation intensity. Rotate the body, feet, shoulders, face angle, and gaze to the target facing, but keep identity details attached according to the accepted target-direction anchor.
- For cyclic locomotion, do not let a single running/walking pose anchor determine every frame's leg phase. When a multi-pose motion reference is attached, use it for foot contacts.
- Prefer a subtler animation over any change that mutates the character identity.


State-specific requirements:
- Show locomotion through body, arm, leg, hair, and prop movement only.
- Use distinct gait poses that create a readable cycle instead of repeated standing or static bobbing.
- Do not draw speed lines, dust clouds, floor shadows, motion trails, or detached motion effects.

Transparency and artifact rules:
- Prefer pose, expression, and silhouette changes over decorative effects.
- Effects are allowed only when state-relevant, opaque, hard-edged, sprite-like, fully inside the same frame slot, and physically touching or overlapping the character silhouette.
- Do not draw detached effects: floating stars, loose sparkles, floating punctuation, floating icons, separated smoke clouds, loose dust, disconnected outline bits, or stray pixels.
- Do not draw wave marks, motion arcs, speed lines, action streaks, afterimages, blur, smears, halos, glows, auras, floor patches, cast shadows, contact shadows, drop shadows, oval floor shadows, landing marks, or impact bursts.
- Do not include text, labels, frame numbers, visible grids, guide marks, speech bubbles, thought bubbles, UI panels, code snippets, scenery, checkerboard transparency, white backgrounds, or black backgrounds.
- Reject any pose that is cropped, overlaps another pose, crosses into a neighboring frame slot, or creates a separate disconnected component that is not attached to the character.

Layout requirements:
- Exactly 6 full-body frames, left to right, in one horizontal row.
- The attached layout guide shows the 6 frame boxes, inner safe area, and centers for this row. Follow its slot count, spacing, centering, and padding.
- Do not reproduce the layout guide itself: no visible boxes, guide lines, center marks, labels, guide colors, or guide background may appear in the output.
- Treat the image as 6 equal-width invisible 100x100 frame slots. Fill every slot: each requested slot must contain exactly one complete full-body pose.
- Spread the 6 poses evenly across the whole image width. Do not leave any requested slot blank or create large empty gaps between poses.
- Center one complete pose in each slot. No pose may cross into the neighboring slot.
- Use a perfectly flat pure green #00FF00 chroma-key background across the whole image.
- Do not use #00FF00, pure green, or chroma-adjacent colors in the character, highlights, props, shadows, or effects.
- Keep the rendering faithful to the attached reference sprite: same outline weight, same palette, same detail level — do not restyle it.
- Keep every frame self-contained with at least 9 px horizontal and 9 px vertical safe padding. No character body part should be clipped by the frame slot.
- Avoid motion blur. Use clear pose changes readable at 100x100.
- Preserve the same silhouette, face, proportions, palette, material, and props across every frame.

Output only the sprite strip image.


PIXEL GRID (most important): draw on a COARSE pixel grid. Every art pixel is one uniform square block of a single flat color; all blocks are the same size across the whole strip and aligned to one grid. The character is about 42 blocks tall in every frame (feet to the tip of the nightcap) and never taller than 44 blocks. Big chunky blocks, no sub-block detail, no anti-aliasing, no gradients, no blur, no texture noise inside blocks. Keep exactly the same poses, timing and character design as the attached previous strip of this state (it is the motion reference) — only redraw it cleanly on this coarse grid.


BLOCK SIZE (most important): the LAST attached image is a clean reference of this same character drawn on the exact pixel grid to use. Use exactly the same square block size as that reference, and draw the character at the same body size (the same number of blocks tall as in its first frame). Every frame must use this block size. Poses come from the third attached image (the previous strip of this state).
