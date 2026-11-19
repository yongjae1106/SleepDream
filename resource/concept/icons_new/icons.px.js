// 새 베개 아이콘: AI 생성 그림(*_sq.png)을 26x26 도트로 줄여 팔레트에 맞추고 selout 테두리 -> 28x28 (게임에서 2배 = 56px)
pal({ k: "#0d0510", w: "#f4ece6" })
shades("12345", "#4a2766")      // 보라
shades("6789", "#d0303f")       // 진홍·빨강
sprite("pillow_nightmare", { w: 26, h: 26, selout: "k" }, image("pillow_nightmare_sq.png", 0, 0, { w: 26, palette: "k123456789" }))
sprite("pillow_monster", { w: 26, h: 26, selout: "k" }, image("pillow_monster_sq.png", 0, 0, { w: 26, palette: "kw123456789" }))
