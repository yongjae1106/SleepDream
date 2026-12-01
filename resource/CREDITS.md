# 리소스 출처 / 크레딧

PRD 5장 규칙: 에셋 이름, 제작자, 출처, 라이선스, AI 생성 이미지는 사용한 툴을 기록한다.

## AI 생성 이미지 (도트)

| 리소스 | 생성 | 후처리 |
|---|---|---|
| 주인공 시안 3종 `concept/player/` | ai-image-creator → OpenRouter `openai/gpt-image-2.5-sunburst` | — |
| 주인공 시트 `player/player.png` | 같은 모델, 시안 C + sprite-gen 배치 가이드 참조 | sprite-gen extract(pixel-unfake) + compose-atlas |
| 졸린 양 `enemies/sheep.png` | 같은 모델, 시안 C 그림체 참조 | sprite-gen (64px 칸) |
| 그림자 `enemies/shadow.png` | 같은 모델, 시안 C 그림체 참조 | sprite-gen |
| 누르미 `enemies/nurumi.png`, `nurumi_rage.png` | 같은 모델, 시안 C·그림자 참조 | sprite-gen, RAGE 는 sprite-gen recolor 팔레트 교체 |

| 꿈 방 먼 배경 4종 `backgrounds/<방>_far.png` | 같은 모델, "원본 2px 작은 도트" 지시로 생성(`concept/backgrounds/*_far_fine.png`) | tools/build_backgrounds.py: 알파 고정, sprite-gen background-tile 반복 타일, 2px 격자 맞춤(축소 없음) |
| 꿈 방 중간 장식 `backgrounds/props/` | 같은 모델, 투명 배경 | tools/build_backgrounds.py: 소품 단위로 잘라 가장 큰 소품 210px, 2px 도트로 축소 |
| 지형 타일 `tiles/<방>_ground.png`, `tiles/<방>_plat_*.png` | 같은 모델, 방마다 지면 덩어리 + 발판 한 장 | tools/build_tiles.py: 조각 분리, 무늬 주기에 맞춘 가로 반복(구름은 sprite-gen background-tile), 몸통 세로 반복, 칸별 주된 색 축소(2px 도트) |
| 출구 문 `tiles/door_*.png` | 같은 모델, 닫힘/열림/봉쇄 한 장 | tools/build_tiles.py: 3장으로 분리, 높이 120px(주인공의 약 1.35배)로 축소 |
| 장비·스킬 아이콘 `ui/icons/` | 같은 모델, 4x4 아이콘 시트 한 장(`concept/native/icons_1.png`, 프롬프트 `prompts/icons.txt`) | tools/build_icons.py: 실측 격자 112x112 로 복원, 이어진 덩어리 단위로 16개로 나눔 |
| 장비 외형 `player/outfit/`, `player/variants/` | 같은 모델로 원본 상태 줄(`sprites/player/run/raw_gen`)을 참조해 그 부위만 바꿔 다시 그림 (`sprites/player/outfits/<장비>/raw_gen`, 프롬프트 `outfits/prompts/`) | tools/build_outfit_sheets.py: 원본과 같은 정규화 → sprite-gen extract·compose. tools/build_outfits.py: 원본과 비교해 바뀐 부위로 슬롯 레이어를 만듦 |
| 현실 방 `backgrounds/reality_*.png` | 같은 모델 | 배경은 "작은 도트·주인공 비율" 지시로 다시 생성(`reality_bg_fine.png`)해 1280x720, 2px 도트로 맞춤. 침대·상점은 실제 비율로 축소 |

각 생성에 쓴 프롬프트는 `concept/*/prompts/`, `concept/backgrounds/prompts/`, `concept/tiles/prompts/`, `sprites/*/run/prompts/`, `sprites/*/run/gen-log/` 에 있다.

## 이펙트 (pixelfx)

| 리소스 | 원본 | 라이선스 |
|---|---|---|
| 베기 3단 콤보 `effects/slash.png`, `slash_up.png`, `slash_x.png` | pixelfx `melee/sword-slash`, `melee/uppercut`, `melee/double-slash` (https://github.com/patch-gg/pixelfx), 리컬러 옵션은 `effects/slash.recipe.json` | MIT, Copyright (c) 2026 Patch, Copyright (c) 2026 Hugo Duprez. 초승달/잔상/반짝임/불꽃 레시피는 Sprite Fusion 의 오픈소스 slash (https://www.spritefusion.com/pixel-art-vfx/slash) 를 각색한 것 |
| 스킬 `effects/skills/` | pixelfx `ice/ice-lance`(꿈빛 화살), `arcane/mana-burst`·`status/sleep`(자장가), `holy/divine-shield`(꿈 방울), `arcane/star-fall`(별똥별), 옵션은 `effects/skills/recipe.json` | MIT, Copyright (c) 2026 Patch, Copyright (c) 2026 Hugo Duprez |
| 배경 반짝임·반딧불 `effects/ambient/` | pixelfx 엔진(MIT)으로 직접 만든 효과 `nature/twinkle-star`, `critters/firefly` (원본 `effects/ambient/src/`, 색·렌더 옵션 `effects/ambient/recipe.json`) | 엔진 MIT (Patch, Hugo Duprez), 효과 코드는 이 프로젝트에서 작성 |

## 폰트

- 맑은 고딕 (`C:/Windows/Fonts/malgun.ttf`) — Windows 시스템 폰트, 저장소에 포함하지 않음

## 도트가 깨지지 않게: 격자 선언 생성 + 1:1 복원

생성 모델은 도트 블록 크기가 일정하지 않게(예: 6.5px) 그려서, 어떤 비율로 줄여도 1도트짜리 선이 끊기거나 뭉개진다.
그래서 환경 리소스는 생성할 때 "TRUE 48x64 pixel grid" 처럼 격자를 선언하고(`concept/native/`, `concept/backgrounds/*_fine`),
`tools/pixel_tools.py` 의 `snap_declared` 로 그 격자대로 1:1 복원(sprite-gen `_best_phase` + `grid_snap_downscale`) 후 2배로 키운다.
비정수 축소가 없으므로 게임 화면 도트는 2px 로 일정하다.

## 캐릭터 시트 (주인공·양·그림자·누르미)

상태 줄을 "굵은 정사각 블록 격자" 힌트와 기존 줄(동작 참조)을 넣어 다시 생성했다(`sprites/*/run/raw_gen`, 프롬프트는 `prompts_grid`).
모델이 줄마다 블록 크기를 다르게 그려서 `tools/normalize_rows.py` 가 줄마다 실제 블록 크기를 재고(sprite-gen
estimate_pixel_grid_runlen) 1:1 로 복원한 뒤 정확한 8px 격자로 다시 그려 sprite-gen extract 에 넘긴다.
크기는 주인공은 수면모자 면적, 그림자·누르미는 줄별 배율로 맞췄다. 칸을 키워 칸 크기 제한에 걸리는 프레임이 없게 했다.

## 공통 도트 축소 (이전 방식)

`tools/pixel_tools.py`: 64색으로 정리한 뒤 논리 칸마다 가장 많이 쓰인 색을 고르고 2배로 키운다(kCentroid 와 같은 원리).
결과 크기와 무관하게 게임 화면 도트는 2px 로 통일된다.

## 글씨체

| 리소스 | 원본 | 라이선스 |
|---|---|---|
| 도트 글씨체 `fonts/Galmuri7.ttf`, `Galmuri9.ttf`, `Galmuri11.ttf`, `Galmuri11-Bold.ttf`, `Galmuri14.ttf` | 갈무리 v2.40.4, Lee Minseo (https://github.com/quiple/galmuri) | SIL Open Font License 1.1 (`fonts/Galmuri-OFL.txt`) |
