# Phong cách hình ảnh & công thức dựng shot

## DNA hình ảnh (đã khoá trong code — không cần mô tả lại)

- **Style `vivid` (mặc định):** bối cảnh màu rõ ràng — trời xanh, mặt trời xoay tia, mây trôi, đồi, cây táo, bụi hoa, cỏ đung đưa, lá rơi; phòng có tường, sàn gỗ, cửa sổ rèm bay, đồng hồ chạy, tranh, chậu cây; biển có sóng; đêm có sao nhấp nháy, đom đóm. Viền nâu `#6e5b47` mềm hơn viền nhân vật để nhân vật luôn nổi lên trước.
- Trang phục vivid: áo màu bão hoà có hoạ tiết (sọc, chấm bi, sao, hoa), quần tương phản, giày màu, da ấm `#f3d5b5`, má hồng. Mỗi preset một bộ màu riêng — hai nhân vật cạnh nhau luôn phân biệt được.
- Chuyển động vivid: tư thế đổi có độ nảy (overshoot), người nói nhún nhẹ, máy quay đẩy vào + trôi chậm, biểu tượng cảm xúc tự sinh.
- Style `classic`: nền kem `#F6F3D8`, bối cảnh nét mảnh màu be nhạt, nhân vật xám — dùng khi muốn giống clip mẫu tối giản.
- Nhân vật: đầu "hạt đậu" to (≈1/3 chiều cao), mắt bầu dục màu kem con ngươi đen có chấm sáng, mũi tròn lồi, lông mày đen dày; thân ống mảnh; tay "mì sợi" đen với bàn tay tròn đen kiểu găng; chân ống màu da, bàn chân dẹt xám to.
- Viền đen dày, bóng nhẹ phía sau đầu, bóng mờ dưới chân.
- Đám đông = nhân vật `ghost` mờ 42%.
- Cận cảm xúc = nền `drama` (hồng toả tròn) + `speed_lines` khi sốc cực độ. Vivid có thêm `rays` (đắc thắng), `love`, `shock`, `gloom` (thất bại).
- Chữ: Nunito 900 (bong bóng, thẻ CTA cuối), Anton (từ tượng thanh), watermark trắng mờ dưới chân.

## Ngữ pháp máy quay

| Mục đích | Khung | Ghi chú |
|---|---|---|
| Thiết lập / hành động toàn thân / hậu quả | `wide` | luôn mở clip bằng wide hoặc full |
| Hai người tương tác | `full` + `on: [a, b]` | |
| Hành động tay (nhặt, ném, cầm) | `medium` | |
| Cảm xúc, nảy ý, tức giận | `close` + `bg: drama` + `zoom: [1, 1.1]` | 0.8–1.1s |
| Sốc tột độ, punchline | `xclose` + `face: 0` + `speed_lines` + `shake` người | 0.7–1.0s |
| Đuổi bắt | `wide` + `track: true` hoặc nhân vật chạy ra khỏi khung | |

Quy tắc: không đặt 2 shot cùng khung + cùng góc liền nhau; xen kẽ rộng ↔ cận. Giữ hướng nhìn nhất quán (A bên trái nhìn phải, B bên phải nhìn trái) trong toàn clip.

## Recipe — dán và sửa

### Trượt vỏ chuối
```json
"chars": {"a": [
  {"t": 0, "x": 250, "face": 1, "pose": "walk", "expr": "happy", "move_to": [430, null], "dur": 0.7},
  {"t": 0.7, "pose": "slip", "expr": "shock", "vocal": "ow", "blend": 0.06},
  {"t": 1.0, "pose": "lie", "expr": "dizzy", "blend": 0.08, "bounce": 0.25}]},
"props": [{"type": "banana_peel", "x": 440, "keys": [{"t": 0.7, "x": 440}, {"t": 1.1, "x": 360, "rot": -160, "arc": 160}]}],
"fx": [{"t": 1.0, "type": "impact", "x": 380, "y": 950, "text": "BỊCH!"}, {"t": 1.05, "type": "stars", "on": "a", "at": "head", "dur": 0.5}],
"sfx": [{"t": 0.7, "name": "slip"}, {"t": 1.0, "name": "thud"}],
"cam": {"frame": "wide", "shake": [[1.0, 0.3, 14]]}
```

### Cười chỉ trỏ (kẻ bắt nạt + đám đông)
```json
"cam": {"frame": "full", "on": ["b", "g1"], "zoom": [1.0, 1.06]},
"chars": {
  "b":  [{"t": 0, "x": 690, "face": -1, "pose": "point_laugh", "expr": "laugh", "vocal": "laugh"}, {"t": 0.4, "pose": "laughing", "say": "Há há há!"}],
  "g1": [{"t": 0.1, "x": 800, "face": -1, "pose": "laughing", "expr": "laugh"}],
  "g2": [{"t": 0, "x": 880, "face": -1, "pose": "laugh_back", "expr": "laugh"}]},
"sfx": [{"t": 0.2, "name": "crowd_laugh", "vol": 0.5}]
```

### Nảy ý / nổi giận (cận)
```json
"cam": {"frame": "close", "on": "a", "bg": "drama", "zoom": [1.0, 1.12]},
"chars": {"a": [{"t": 0, "x": 400, "face": 1, "pose": "stand", "expr": "angry"}, {"t": 0.35, "expr": "rage", "shake": 2.5, "vocal": "angry"}]},
"fx": [{"t": 0.35, "type": "anger", "on": "a", "at": "head_top", "dx": -40, "dy": 30}]
```
Biến thể ý tưởng: `expr: determined` + `{"type": "lightbulb", "on": "a", "at": "head_top", "dy": -20}`.

### Ném đồ trúng mặt
```json
"chars": {
  "a": [{"t": 0, "x": 380, "face": 1, "pose": "throw_windup", "expr": "evil", "hold": "poop"},
        {"t": 0.5, "pose": "throw", "expr": "grin", "hold": null, "blend": 0.05}],
  "b": [{"t": 0, "x": 620, "face": -1, "pose": "hands_up", "expr": "panic"},
        {"t": 0.85, "pose": "stunned", "expr": "gross", "extras": ["green"], "bounce": 0.2}]},
"props": [{"type": "poop", "from": 0.5, "until": 0.85, "x": 430, "y": 760,
  "keys": [{"t": 0.5, "x": 430, "y": 760}, {"t": 0.85, "x": 640, "y": 640, "rot": 360, "arc": 120, "ease": "linear"}]}],
"fx": [{"t": 0.85, "type": "splash", "on": "b", "at": "head", "color": "#6e4126"},
       {"t": 0.85, "type": "text_pop", "on": "b", "at": "head_top", "dy": -40, "text": "BẸP!"},
       {"t": 0.85, "type": "flash", "dur": 0.2}],
"sfx": [{"t": 0.5, "name": "whoosh"}, {"t": 0.85, "name": "splat"}]
```
Vị trí tay khi ném: y ≈ 1000 − 0.6×chiều cao nhân vật (người lớn ≈ 760, trẻ con ≈ 830). Đầu người lớn y ≈ 620–650, trẻ con ≈ 760.

### Sốc tột độ (punchline)
```json
"cam": {"frame": "xclose", "on": "b", "bg": "drama", "zoom": [1.0, 1.12]},
"chars": {"b": [{"t": 0, "x": 600, "face": 0, "pose": "stand", "expr": "panic", "shake": 3, "vocal": "scream"}]},
"fx": [{"t": 0, "type": "speed_lines", "dur": 0.9}, {"t": 0.1, "type": "sweat_fly", "on": "b", "at": "head"}],
"sfx": [{"t": 0, "name": "record_scratch"}]
```

### Lén lút
```json
"chars": {"a": [{"t": 0, "x": 300, "face": 1, "pose": "sneak", "expr": "evil", "move_to": [470, null], "dur": 0.9}, {"t": 1.0, "pose": "peek"}]},
"sfx": [{"t": 0, "name": "tiptoe", "vol": 0.6}]
```
+ đoạn nhạc `sneaky`.

### Bị bắt quả tang (người lớn hiện ra)
```json
"chars": {"me": [{"t": 0, "x": 760, "face": -1, "pose": "peek", "expr": "angry", "opacity": 0},
                 {"t": 0.3, "opacity": 1}, {"t": 0.6, "pose": "hands_hips", "expr": "rage", "shake": 1.5}]},
"props": [{"type": "door", "x": 820}],
"sfx": [{"t": 0.2, "name": "squeak"}, {"t": 0.6, "name": "heartbeat"}]
```

### Đám đông hoảng loạn rồi bỏ chạy
```json
"g1": [{"t": 0, "x": 710, "face": 0, "pose": "hands_up", "expr": "scared"}],
"g2": [{"t": 0.2, "x": 820, "face": 1, "pose": "panic_run", "expr": "panic", "move_to": [1300, null], "dur": 1.0}],
"sfx": [{"t": 0.3, "name": "crowd_scream", "vol": 0.5}, {"t": 0.2, "name": "cartoon_run"}]
```

### Trúng nhầm người
Nhân vật mục tiêu `crouch` (né) đúng lúc vật bay qua; người thứ ba đi vào khung (`walk` + `move_to`) và ăn đòn (`fall_fwd` / `stunned` + `impact` + `stars`).

### "Vài giờ sau…"
```json
{"dur": 1.0, "cam": {"frame": "wide", "no_setting": true}, "text": [{"t": 0, "text": "3 TIẾNG SAU...", "pos": "center", "size": 1.3}], "sfx": [{"t": 0, "name": "crickets"}]}
```

### Kết thúc có nút + CTA
Shot cuối 1.8–2.4s: kẻ thắng `laughing`/`smug`, kẻ thua `sit_ground` + `cry` + `rain_cloud`, đám đông `cover_mouth`/`facepalm`, `sad_trombone` hoặc `rimshot`. Thẻ CTA cuối (outro) hiện 3s cuối (`outro.dur`), đứng yên đến khung hình cuối cùng.

## Kiểm soát chất lượng hình

- Nhân vật không chồng mặt lên nhau (trừ ghost). Khoảng cách tối thiểu 90.
- Bong bóng thoại ≤ 6 từ. Nhiều hơn → tách beat.
- Cận `xclose` dùng `face: 0` (chính diện) để thấy cả hai mắt.
- Nền tối (`night`) tự làm mờ bối cảnh; nhân vật vẫn sáng.
