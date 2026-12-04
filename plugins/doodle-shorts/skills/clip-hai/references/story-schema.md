# Story JSON — đặc tả đầy đủ

Một clip = một file `story.json`. Renderer đọc file này và tự vẽ, tự lồng tiếng, tự dựng.
Tên hợp lệ (pose, expr, prop, fx, sfx, mood…) luôn lấy từ `python3 scripts/catalog.py` — đó là nguồn sự thật, khớp với code.
Ảnh tham chiếu: `assets/catalog/poses.png`, `expressions.png`, `props.png`, `presets.png` — mở xem trước khi chọn.

## Hệ toạ độ

- Sân khấu: **x từ 0 đến 1000**, mặt đất **y = 1000**, trục y hướng **xuống**.
- Một người lớn cao ~420 đơn vị, trẻ con ~290. Đứng trên đất thì không cần ghi `y`.
- Cảnh `wide` thấy khoảng x = 70…930. Đặt nhân vật trong **x 150…850** để không bị cắt.
- Khoảng cách giữa hai người đứng nói chuyện: **≥160 (người lớn) / ≥130 (trẻ con)**, 200+ nếu có `chubby`, tư thế `bow`/`push`/`point` (tay vươn xa). Nhân vật chính không được chồng đầu nhau. Đám đông ghost: cách nhau 70–90 (cho phép chồng một phần).
- Ra/vào khung: dùng x < 0 hoặc x > 1100.

## Cấp cao nhất

```json
{
  "title": "Tên clip (tiếng Việt có dấu được)",
  "slug": "ten-file-khong-dau",          // tên file mp4
  "formula": "karma",                     // ghi chú công thức gag (tham khảo, không bắt buộc)
  "fps": 24,                              // 24 = cảm giác hoạt hình; 30 cũng được
  "size": [1080, 1920],                   // 9:16 chuẩn Reels/TikTok/Shorts
  "brand": {"handle": "@TenKenh", "watermark": true, "watermark_y": 0.725},
  "style": "vivid",                       // vivid (mặc định): bối cảnh màu rực + chuyển động nền, trang phục sặc sỡ có hoạ tiết, má hồng, tư thế nảy, máy quay trôi nhẹ | classic: nét be nhạt kiểu cũ
  "auto_fx": true,                        // (vivid) biểu tượng cảm xúc + hành động tự động: gân giận, giọt mồ hôi, tim bay, vạch u ám, lấp lánh, gai sốc, sao chóng mặt, vệt tốc độ + bụi khi chạy, bụi khi ngã
  "setting": "park",                      // bối cảnh mặc định: park, street, beach, night, room, bedroom, classroom, kitchen, bathroom, office, plain
  "bg": "cream",                          // nền mặc định: cream | drama | night | dark | blue | pink | green | "#hex"
  "cast": { ... },
  "music": [ {"from": 0, "mood": "bouncy"}, ... ],
  "music_vol": 0.32, "sfx_vol": 0.9, "voice_vol": 0.95,   // tuỳ chọn
  "auto_sfx": true,                       // SFX tự sinh theo hành động (tư thế, bước chân, đạo cụ bay/rơi, con vật, cắt cảnh, fx) — mặc định bật
  "auto_sfx_vol": 1.0, "sfx_reverb": 0.14, "voice_reverb": 0.06,   // tuỳ chọn
  "voice": {"engine": "auto"},            // auto: file voice/ (ElevenLabs) -> edge-tts -> ú ớ | "gibberish": luôn ú ớ
  "captions": [ {"t0": 0.5, "t1": 2.0, "text": "phụ đề toàn cục"} ],  // tuỳ chọn (dùng khi có giọng đọc thật)
  "shots": [ ... ],
  "outro": {"text": "Follow {handle} để xem tập sau!", "dur": 3.0, "tag": "Tập mới mỗi ngày"},   // thẻ CTA: hiện `dur` giây cuối, đứng yên đến hết video
  "cover_t": 6.9,                         // tuỳ chọn: giây lấy ảnh bìa (mặc định: shot cận mạnh nhất)
  "publish": { ... }
}
```

## cast — dàn nhân vật

```json
"cast": {
  "teo":  {"preset": "kid"},
  "ongba":{"preset": "elder"},
  "me":   {"preset": "mom", "shirt": "#e4b9a8"},
  "x1":   {"preset": "adult", "ghost": true}
}
```

- `preset`: adult, man, kid, girl, baby, elder, grandpa, woman, mom, dad, grandma, teacher, chubby, tall, boss, cool.
- `tts` (giọng đọc): `{"eleven": "<voice_id>", "file_speed": 1.12, "file_pitch": 1.0, "edge": "vi-VN-HoaiMyNeural", "edge_rate": "+10%", "edge_pitch": "+20Hz", "speed": 1.08, "pitch": 2}`. Bỏ trống → lấy từ `channel.json > voices.<id>` rồi mặc định theo preset.
- Ghi đè bất kỳ thuộc tính: `hair` (none, tuft, spiky, sidepart, bowl, long, bun, pigtails, curly, cap, bald_ring, wrap, mohawk), `hair_color`, `skin`, `shirt` (màu áo, null = cởi trần kiểu doodle), `bottom` (shorts, pants, skirt, dress, diaper, none), `bottom_color`, `mustache`, `glasses`, `wrinkles`, `lashes`, `accessory` (tie, sunglasses), `cap_color`, `voice` (cao độ giọng: 0.75 trầm … 2.2 em bé), `eye_scale`, `nose_scale`.
- Trang phục (style vivid tự gán bộ màu nổi theo preset; ghi đè được): `shirt`, `pattern` (none, stripes, dots, stars, flowers), `pattern_color`, `bottom_color`, `foot` (màu giày), `cheeks` (true/false má hồng). Ví dụ: `{"preset": "kid", "shirt": "#7bd389", "pattern": "dots", "pattern_color": "#ffffff", "foot": "#ff4f4f"}`.
- `ghost: true` → nhân vật nền mờ 42% (đám đông kiểu clip mẫu). `ghost_opacity` để chỉnh.
- Giữ **id tiếng Việt không dấu, ngắn** (teo, me, bo, ongba, coGiao).

## shots — danh sách cảnh (cắt cứng giữa các shot)

```json
{
  "dur": 1.4,
  "setting": "park",                 // tuỳ chọn, ghi đè
  "cam": {...},
  "chars": { "teo": [beat, beat, ...], ... },
  "props": [ ... ],
  "fx": [ ... ],
  "sfx": [ ... ],
  "bubbles": [ ... ],
  "text": [ ... ],
  "cut_sfx": true                    // false = bỏ tiếng "vụt" tự động khi cắt vào cận
}
```

Mọi thời gian `t` bên trong shot là **giây tính từ đầu shot** (không phải đầu clip).
Nhân vật **không được liệt kê trong shot thì không xuất hiện** ở shot đó. Mỗi shot phải đặt lại `x` cho từng nhân vật (giữ liên tục vị trí giữa các shot!).

### cam — máy quay

| key | ý nghĩa |
|---|---|
| `frame` | `wide` (toàn sân khấu, mặc định), `full` (toàn thân nhóm nhân vật), `medium` (từ gối trở lên), `close` (đầu + vai), `xclose` (mặt choán khung) |
| `on` | id nhân vật hoặc mảng id để lấy khung; hoặc `[x, y]` điểm cố định |
| `zoom` | `[z0, z1]` zoom dần trong shot (mặc định `[1.0, 1.035]`); `1.15` = đẩy vào mạnh |
| `punch` | giây xảy ra cú zoom giật (ví dụ `0.4`) |
| `shake` | `[[t, dur, biên_độ_px], ...]` rung máy (10 nhẹ, 20 mạnh, 30 động đất) |
| `bg` | nền shot: `drama` (hồng toả tròn — dùng cho cận cảm xúc), `rays` (tia nắng vàng xoay — đắc thắng, khoe), `love` (hồng tia xoay — mê mẩn), `shock` (tia đỏ cam — sốc), `gloom` (xanh xám vệt mưa — buồn, thất bại), `night`, `dark`, `cream`, `#hex`, hoặc `["#trong", "#ngoai"]` gradient |
| `track` | `true` = máy bám theo nhân vật khi họ di chuyển (mặc định khoá khung tại t=0) |
| `at` | thời điểm (s) lấy khung khi `track` false |
| `pan` | `[[dx0,dy0],[dx1,dy1]]` lia máy |
| `dx`, `dy`, `w`, `x`, `y` | tinh chỉnh tâm/độ rộng khung (đơn vị thế giới) |
| `no_setting` | `true` = ẩn bối cảnh (nền trơn) |
| `drift` | (vivid) `false` = tắt máy quay tự trôi/đẩy nhẹ trong shot |

### beat — hành động của nhân vật

Beat đầu tiên của mỗi nhân vật **bắt buộc có `x`**. Các beat sau chỉ ghi cái thay đổi.

```json
{"t": 0, "x": 300, "face": 1, "pose": "walk", "expr": "happy", "move_to": [480, null], "dur": 0.8}
```

| key | ý nghĩa |
|---|---|
| `t` | thời điểm beat (s, trong shot) |
| `x`, `y` | đặt vị trí tức thì (y mặc định 1000 = đứng đất) |
| `move_to` | `[x, y]` di chuyển tới (null = giữ trục đó) trong `dur` giây; `ease`: linear/inout/out/in/back/elastic; `arc`: độ cao nhảy vòng cung |
| `end_pose` | tư thế khi đi xong (pose walk/run/sneak/panic_run tự về `stand`) |
| `face` | `1` nhìn phải, `-1` nhìn trái, `0` chính diện (dùng cho cận mặt hoảng hốt, đám đông giơ tay) |
| `pose` | xem catalog. Chu kỳ tự động: walk, run, panic_run, sneak, dance, wave, flail, stomp, tremble, laughing |
| `blend` | thời gian chuyển tư thế (mặc định 0.12s; 0.05 = giật nhanh kiểu hoạt hình) |
| `expr` | biểu cảm (xem catalog) |
| `extras` | thêm hiệu ứng mặt: `sweat`, `tears`, `stream_tears`, `blush`, `vein`, `pale`, `green` (buồn nôn), `red` (giận đỏ mặt) |
| `look` | hướng con ngươi `[x, y]` (-1..1), hoặc `"camera"`, `"back"`, `"up"`, `"down"` |
| `say` | câu thoại tiếng Việt → bong bóng + **giọng đọc thật** + nhép miệng khớp âm lượng giọng. Thời lượng bong bóng/miệng = độ dài file giọng (tự đo). Nguồn giọng: `voice/<file>.mp3` (ElevenLabs, xem `voices.py`) → edge-tts → ú ớ. `bubble`: `say` / `shout` (răng cưa) / `think` (mây) |
| `tone` | gợi ý cảm xúc khi thu giọng (mặc định suy từ `expr`: smug→"smug, teasing", cry→"crying"…) |
| `voice_text` | câu đọc khác chữ trên bong bóng (vd. bong bóng "Hả?!", đọc "Hảaa?!") |
| `voice_fx` | `{"speed": 1.2, "pitch": 1.5}` chỉnh riêng câu này (tốc độ ×, cao độ nửa cung) |
| `talk` | số giây nhép miệng (không bong bóng) |
| `vocal` | tiếng người: scream, gasp, laugh, giggle, cry, eww, huh, hmm, yay, ugh, ow, oh_no, wow, angry, yell, burp, sneeze, whimper, crowd_* |
| `voice_file` | đường dẫn file giọng thật (wav/mp3, tương đối với story.json) thay cho giọng ú ớ |
| `mute` | `true` = có bong bóng nhưng không phát giọng |
| `hold` / `hold_b` | cầm đạo cụ ở tay trước / tay sau: `"poop"` hoặc `{"prop":"poop","scale":0.8,"rot":20,"dx":0,"dy":0,"text":"10"}`; `null` = buông |
| `shake` | rung người (2 sợ hãi, 4 run bần bật) — giữ đến beat sau |
| `bounce` | nảy co giãn tại thời điểm beat (0.2–0.4) — dùng khi tiếp đất, bị đánh trúng |
| `rot` | xoay cả người (độ), `rot_dur` để xoay từ từ; `spin` = độ/giây quay liên tục |
| `scale` | phóng to/thu nhỏ nhân vật (1.0 chuẩn) |
| `opacity` | 0..1 (hiện ra / biến mất) |
| `z` | thứ tự vẽ (lớn hơn = ở trước) |
| `speed` | tốc độ chu kỳ đi/chạy (1.0 chuẩn) |

Tư thế tuỳ biến: `"pose": {"base": "stand", "hf": ["mouth", 0.2, 0], "lean": 10}` — `hf`/`hb` là tay trước/sau theo đơn vị chiều dài tay tính từ vai, hoặc điểm neo `mouth, eyes, chin, ear, face, belly, hip, head_top, back_head, ground`; `ff`/`fb` chân; `lean` cúi người; `tilt` nghiêng đầu; `drop` hạ hông; `lift` nhấc bổng; `rot`.

### props — đạo cụ trong cảnh

```json
{"type": "banana_peel", "x": 440, "y": 1000, "scale": 1, "rot": 0, "flip": 1, "front": false,
 "from": 0.0, "until": 9, "text": "0",
 "keys": [{"t": 0.7, "x": 440}, {"t": 1.1, "x": 360, "y": 1000, "rot": -160, "arc": 160, "ease": "linear"}]}
```

- Gốc toạ độ prop = đáy giữa (đặt `y: 1000` là nằm trên đất).
- `keys`: chuyển động theo khung khoá; `arc` tạo đường bay vòng cung (ném), `opacity`, `scale` cũng tween được.
- `from` / `until`: thời gian prop hiện diện (dùng để "chuyển giao" giữa tay nhân vật và prop bay).
- `front: true` vẽ đè lên nhân vật (ví dụ thùng rác che người).
- `sign` và `report` có `text` (bảng chữ, tờ điểm "0").

**Mẹo ném đồ:** beat `throw_windup` + `hold` → beat `throw` + `"hold": null` tại t; prop bay có `from` = đúng t đó, key đầu đặt gần tay, key sau đến mục tiêu với `arc`.

### fx — hiệu ứng

```json
{"t": 1.0, "type": "impact", "x": 380, "y": 950, "text": "BỊCH!", "scale": 1.0, "dur": 0.45}
{"t": 0.3, "type": "anger", "on": "teo", "at": "head_top", "dx": -40, "dy": 30}
```

- Đặt theo toạ độ (`x`, `y`) hoặc gắn nhân vật: `on` + `at` (`head`, `head_top`, `mouth`, `hand_f`, `hand_b`, `chest`, `hip`, `feet`) + `dx`, `dy`.
- Loại: impact, text_pop, dust, poof, smoke, stink, fart_cloud, sweat_fly, hearts, question, exclaim (`count`: 2 → "!!"), stars, splash (`color`), zzz, anger, sparkle, lightbulb, shock_lines, rain_cloud, confetti, tear_fountain, motion_lines (`dir`: -1 vệt về trái / 1 về phải), skull, music_notes, dollar, fire, ghost; toàn màn hình: `flash` (`strength`), `speed_lines` (`cx`, `cy` tâm 0..1).
- `sfx`: tên âm thanh riêng cho fx, hoặc `false` để tắt tiếng tự động.
- Hiệu ứng tự động (`auto_fx`, style vivid) chạy theo `expr` và `pose` của nhân vật — không cần đặt fx tay cho gân giận, mồ hôi, tim, sao... Tắt cho một shot: `"auto_fx": false` trên shot; cho một nhân vật trong một beat: `"auto_fx": false` trên beat.

### sfx — âm thanh đặt tay

```json
{"t": 0.7, "name": "slip", "vol": 0.8, "pan": 0.0, "voice": 1.0}
```
`name` là SFX (catalog) hoặc vocal (crowd_laugh…). `voice` chỉ áp dụng cho vocal.

**SFX tự động** (khỏi phải đặt tay): vào tư thế `slip/fall_fwd/lie/sit_ground/jump/throw/kick/slap/eat/stomp…` → slip/thud/boing/whoosh/slap/chomp; `walk/run/sneak` → bước chân đúng nhịp chân; `run` xa → zip; đổi sang `expr` sốc → "bwip"; đạo cụ bay nhanh → whoosh, chạm đích → tiếng theo loại (poop/egg/cake → splat, pan → pan_hit, rock → thud, shoe → bonk, ball → boing…); `dog` sủa + tiếng chân, `bird` vỗ cánh + hót, `cat` meo, `chicken` cục tác (đặt thời điểm kêu bằng `"call_at"` trên prop); cắt sang cận → swish, `xclose` → boom trầm; rung máy → thud; bong bóng thoại → blip; fx → tiếng tương ứng.
SFX đặt tay luôn thắng: tiếng tự động gần nó (< 0.07s) bị bỏ để không chồng. Tắt: `"sfx": false` trên beat/prop/fx, `"auto_sfx": false` trên shot hoặc story; chọn tiếng khác: `"sfx": "name"` trên prop/fx.

### bubbles — bong bóng thoại đặt tay (ngoài `say`)

```json
{"t": 0.1, "dur": 0.9, "on": "teo", "text": "Hừm...", "kind": "think", "side": 1, "size": 1.0}
```

### text — chữ trên màn hình trong shot

```json
{"t": 0, "dur": 1.2, "text": "3 TIẾNG SAU...", "pos": "center", "style": "outline", "size": 1.2, "color": "#ffffff"}
```
`pos`: top, upper, center, lower. `style`: `outline` (chữ trắng viền đen) / `box` (hộp trắng).

### music — nhạc nền theo đoạn

```json
"music": [{"from": 0, "mood": "bouncy"}, {"from": 4.6, "mood": "sneaky"}, {"from": 6.5, "mood": "none"}, {"from": 8.2, "mood": "silly"}]
```
`from`/`to` là giây **toàn clip**. Mood: bouncy, happy, silly, sneaky, dramatic, suspense, sad, chase, epic, lofi, none. `vol` để chỉnh từng đoạn. Tính mốc giây = cộng dồn `dur` các shot trước.

### publish — gói đăng bài (YouTube Shorts · Facebook Reels · TikTok)

Mỗi lần render tạo `publish.md` (khối copy-dán) + `publish.json`, mỗi nền tảng có **Tiêu đề · Mô tả · Hashtag · Thẻ tags**.

```json
"publish": {
  "title": "Tiêu đề chung (dùng khi nền tảng không có title riêng)",
  "description": "Mô tả chung 1-2 câu + câu kêu gọi tag/bình luận",
  "hashtags": ["hoathinh", "hai", "banthan"],          // không dấu, không cách; engine tự chuẩn hoá
  "tags": ["hoạt hình hài", "clip hài", "bạn thân"],     // từ khoá tìm kiếm, CÓ dấu; engine tự thêm bản không dấu (YT/FB)
  "youtube":  {"title": "≤ 100 ký tự, engine tự thêm #shorts", "description": "kể 2 câu + câu hỏi", "hashtags": [...3-5], "tags": [...]},
  "facebook": {"title": "ngắn, có emoji", "description": "câu hài + 👉 tag bạn bè", "hashtags": [...3-5], "tags": [...]},
  "tiktok":   {"title": "≤ 90 ký tự (câu mồi)", "description": "≤ 150 ký tự trước hashtag", "hashtags": [...4-6], "tags": [...]},
  "pinned_comment": "Câu hỏi 2 lựa chọn"
}
```

Engine tự: thêm hashtag bắt buộc (#shorts · #reels · #xuhuong #fyp), câu CTA theo dõi `{handle}`, dòng series (YouTube), cắt theo giới hạn (YouTube tags ≤ 500 ký tự, title ≤ 100…) và in cảnh báo. Thiếu trường nào → lấy trường chung. Chạy riêng: `render.py story.json --publish`.

## Lỗi thường gặp

- Quên `x` ở beat đầu → lỗi. Quên đưa nhân vật vào shot → nhân vật biến mất.
- `cam.on` trỏ tới nhân vật không có trong shot → lỗi.
- `t` của beat > `dur` shot → không bao giờ chạy (cảnh báo).
- Emoji trên màn hình tự bị lọc (font không có emoji) — emoji chỉ để trong `publish`.
- Nhân vật `face: -1` thì tay trước (`hf`) chỉ về bên trái.
