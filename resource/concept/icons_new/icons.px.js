// 베개 아이콘 (2026-11-27 새 디자인): 게임 속 베개 그림(nightmare_codex3/*_master_raw.png, 8배로 키운 *_sq.png)을
// 26x26 도트로 줄여 팔레트에 맞추고 selout 테두리 -> 28x28 (게임에서 2배 = 56px)
pal({ k: "#1a0a18", w: "#f0dce6" })
shades("12345", "#6a2f5e")      // 자두·보라
shades("678", "#c0425a")        // 톤 다운된 진홍
sprite("pillow_nightmare", { w: 26, h: 26, selout: "k" }, image("pillow_nightmare_sq.png", 0, 0, { w: 26, palette: "12345678" }))
sprite("pillow_monster", { w: 26, h: 26, selout: "k" }, image("pillow_monster_sq.png", 0, 0, { w: 26, palette: "w12345678" }))
