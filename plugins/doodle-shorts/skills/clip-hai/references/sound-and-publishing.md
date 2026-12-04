# Âm thanh & đăng bài

## A. Thiết kế âm thanh

Toàn bộ âm thanh được tổng hợp bằng code → **không vi phạm bản quyền**, đăng kiếm tiền được.

### Ba lớp
1. **Nhạc nền** (`music`): đổi mood theo nhịp truyện. Tự hạ sâu (≈ -11 dB) khi có thoại thật.
2. **SFX**: phần lớn **tự sinh từ hành động** (xem story-schema mục SFX tự động) — chỉ đặt tay cho khoảnh khắc đặc biệt (record_scratch, rimshot, slide_down trước cú rơi…).
3. **Thoại tiếng Việt thật** (`say`): ưu tiên giọng ElevenLabs → edge-tts → giọng ú ớ. Miệng nhép theo âm lượng giọng, bong bóng hiện đúng độ dài câu.

### Thoại — cách viết cho vui
- Ngắn: 2–7 tiếng/câu, ≤ 2 câu liên tiếp của cùng một người. Có thán từ đời thường: "Ơ kìa!", "Huhu…", "Há há!", "Ủa?", "Thôi xong!", "Ẹẹẹ!".
- Nhân vật nói đúng vai: trẻ con khoe/nhõng nhẽo, người lớn quát, bạn thân cà khịa.
- **Callback**: câu đắc thắng của kẻ cười trước được nạn nhân nói lại ở cuối, đổi 1 chữ ("Cho chừa cái tội khoe!" → "Cho chừa cái tội cười!").
- Câu cảm xúc mạnh (khóc, la) dùng `voice_fx.speed` 1.15–1.25 cho gọn.
- Mỗi câu thật dài 1.5–3s: shot chứa câu đó phải ≥ độ dài câu + 0.1s. `render.py --voices` in bảng thời gian và cảnh báo tràn/chồng — sửa `dur` theo bảng.

### Thu giọng bằng ElevenLabs (khi phiên có connector ElevenLabs)
1. `python3 SKILL_DIR/scripts/voices.py <story.json>` → mỗi câu: `voice_id`, `prompt` (có thẻ cảm xúc `[crying]`…), tên file cần lưu.
2. `creative_create_flow` (1 lần) → với mỗi câu `creative_generate_speech` (`model_id: eleven_v4`, `generations_count: 1`, `voice_id`, `prompt` đúng như bảng, cùng `flow_id`). Gọi song song được; KHÔNG gọi lại để "thử lại" (tốn credit).
3. `creative_get_flow_run_status` đến khi xong → tải từng `media[].url` bằng `curl -o <story folder>/<file>` (host `elevenlabsusercontent.com` phải được phép trong mạng; nếu bị chặn, xin mở đúng host đó).
4. `voices.py` lại → mọi dòng `OK`. Render tự dùng file.
Chi phí ≈ 1 credit/ký tự (≈ 30–50 credit/câu); gói miễn phí 10.000 credit/tháng ≈ 25 clip.
Không có ElevenLabs: `pip install edge-tts` (miễn phí, cần mạng) — giọng `vi-VN-HoaiMyNeural` (nữ) / `vi-VN-NamMinhNeural` (nam), engine tự chỉnh cao độ cho trẻ con. Không mạng → giọng ú ớ hoạt hình.

### Bản đồ khoảnh khắc → âm thanh
| Khoảnh khắc | SFX / vocal |
|---|---|
| Trượt chân | `slip` → `thud` |
| Bị đánh, va chạm | `punch`, `impact`, `bonk`, `pan_hit` (kim loại) |
| Vật bay | `whoosh` (dài), `whoosh_short` |
| Dính bẩn, nước | `splat`, `water_splash` |
| Lén lút | `tiptoe` + mood `sneaky` |
| Phát hiện / bất ngờ | `alert`, `gasp`, `record_scratch` (dừng nhạc) |
| Căng thẳng | `suspense`, `heartbeat`, mood `suspense` |
| Ý tưởng | `ding` (tự có với fx lightbulb) |
| Thất bại | `sad_trombone` |
| Đùa xong | `rimshot` |
| Im lặng ngượng | `crickets` |
| Ăn mừng | `tada`, `crowd_cheer`, `confetti` |
| Bỏ chạy | `cartoon_run`, `zip` |
| Rơi | `slide_down`; bật nhảy: `boing`, `slide_up` |
| Gross | `fart`, `burp`, `crowd_eww`, `gulp` |
| Đám đông | `crowd_laugh`, `crowd_gasp`, `crowd_scream`, `crowd_eww`, `crowd_cheer` |

### Quy tắc nhạc
- Mở clip bằng mood năng lượng (`bouncy`, `happy`, `silly`, `lofi`).
- Khi kế hoạch bắt đầu → `sneaky` / `suspense`.
- **0.3–0.8s trước punchline: `none`** (im lặng + `record_scratch` hoặc chỉ tiếng tim đập) → cú va chạm nghe "đã" hơn.
- Sau punchline → `silly` / `chase` / `sad` (nếu nạn nhân đáng thương giả tạo).
- Mốc `from` tính bằng giây toàn clip = tổng `dur` các shot trước.

### voice_file
Vẫn dùng được: `"voice_file": "lines/teo-01.mp3"` trên beat để chỉ định file cụ thể (ưu tiên cao nhất).

## B. Thông số kỹ thuật đầu ra (renderer đã tự đáp ứng)

- 1080×1920, 9:16, H.264 High, yuv420p, 24fps, `+faststart`.
- AAC 192 kbps 48 kHz stereo, chuẩn hoá **-14 LUFS**, true peak -1.5 dB (chuẩn TikTok/YouTube/Facebook).
- Vùng an toàn: chữ quan trọng nằm trong 12%–78% chiều cao, cách lề trái phải ≥ 6% (UI nền tảng che đáy ~20% và cột phải ~12%).

## C. Đăng bài

Mỗi video có sẵn `publish.md`: với **YouTube Shorts, Facebook Reels, TikTok** — Tiêu đề, Mô tả (đã kèm hashtag + CTA), Hashtag, Thẻ tags. Cách viết từng nền tảng:
- **YouTube Shorts**: tiêu đề = câu mồi + emoji + tên series (≤ 100 ký tự, #shorts tự thêm). Mô tả kể lại 1–2 câu + câu hỏi. Tags: 10–15 từ khoá có dấu (bản không dấu tự thêm), dán vào YouTube Studio → Thẻ.
- **Facebook Reels**: tiêu đề ngắn có emoji; mô tả = câu đùa + "👉 Tag ngay đứa bạn…". Tags dán ở Meta Business Suite.
- **TikTok**: tiêu đề là câu mồi ≤ 90 ký tự; mô tả ≤ 150 ký tự trước hashtag; 4–6 hashtag gồm #xuhuong #fyp; từ khoá đưa vào tiêu đề/mô tả để lên tìm kiếm.

| Nền tảng | Thời lượng tốt | Ghi chú |
|---|---|---|
| TikTok | 8–20s | Caption ngắn + 3–5 hashtag; trả lời bình luận bằng video phần 2 |
| Facebook Reels | 8–30s | Caption câu hỏi; đăng kèm lên Page + chia sẻ nhóm hài |
| YouTube Shorts | 8–30s | Tiêu đề ≤ 95 ký tự có #shorts; mô tả 1–2 dòng |

- Ảnh bìa: `cover.jpg` (khoảnh khắc cận cảm xúc mạnh nhất) — chọn làm thumbnail/cover.
- Giờ đăng gợi ý (VN): 11:30–12:30, 19:30–22:30. Ổn định 1–3 clip/ngày.
- Series: giữ nhân vật cố định và tiêu đề có số tập ("Tèo và ông Ba #12") → tăng follow.
- Bình luận ghim: câu hỏi 2 lựa chọn ngay khi đăng.
- Không xoá rồi đăng lại cùng clip (bị tính trùng lặp). Đăng cùng một file lên 3 nền tảng là OK.
- Watermark kênh luôn bật để chống reup.

## D. Chính sách nội dung

Hài hoạt hình slapstick, "toilet humor" mức hoạt hình (phân, xì hơi) được phép trên cả ba nền tảng. Tránh: máu, vũ khí thật, hành vi nguy hiểm thật dễ bắt chước, quấy rối, nội dung tình dục, xúc phạm nhóm người, dùng người/thương hiệu thật. Nội dung nhắm trẻ em trên YouTube: chọn đúng "Made for kids" nếu đối tượng chính là trẻ em.
