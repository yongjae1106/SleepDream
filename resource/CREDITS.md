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

각 생성에 쓴 프롬프트는 `concept/*/prompts/`, `sprites/*/run/prompts/`, `sprites/*/run/gen-log/` 에 있다.

## 이펙트 (pixelfx)

| 리소스 | 원본 | 라이선스 |
|---|---|---|
| 베기 `effects/slash.png` | pixelfx `melee/sword-slash` (https://github.com/patch-gg/pixelfx), 리컬러 옵션은 `effects/slash.recipe.json` | MIT, Copyright (c) 2026 Patch, Copyright (c) 2026 Hugo Duprez. 초승달/잔상/반짝임/불꽃 레시피는 Sprite Fusion 의 오픈소스 slash (https://www.spritefusion.com/pixel-art-vfx/slash) 를 각색한 것 |

## 폰트

- 맑은 고딕 (`C:/Windows/Fonts/malgun.ttf`) — Windows 시스템 폰트, 저장소에 포함하지 않음
