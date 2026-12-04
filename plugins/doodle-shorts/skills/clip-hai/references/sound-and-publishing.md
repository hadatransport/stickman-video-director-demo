# Âm thanh & đăng bài

## A. Thiết kế âm thanh

Toàn bộ âm thanh được tổng hợp bằng code → **không vi phạm bản quyền**, đăng kiếm tiền được.

### Ba lớp
1. **Nhạc nền** (`music`): đổi mood theo nhịp truyện. Âm lượng tự giảm khi có tiếng nói.
2. **SFX**: chấm câu mọi hành động. Nhiều fx đã tự có tiếng (`auto_sfx`).
3. **Giọng nhân vật**: `say` (ú ớ theo thanh điệu tiếng Việt của câu), `vocal` (hét, cười, khóc…), hoặc `voice_file` (giọng thật).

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

### Giọng thật (tuỳ chọn)
Nếu người dùng muốn giọng thật tiếng Việt: tạo file bằng công cụ TTS có sẵn trong phiên (ví dụ ElevenLabs connector — `creative_generate_speech`), tải về thư mục clip, rồi đặt `"voice_file": "lines/teo-01.mp3"` trong beat (giữ `say` để có bong bóng, renderer sẽ không phát giọng ú ớ). Chỉ làm khi người dùng yêu cầu — mặc định giọng ú ớ hợp format và xem được toàn cầu.

## B. Thông số kỹ thuật đầu ra (renderer đã tự đáp ứng)

- 1080×1920, 9:16, H.264 High, yuv420p, 24fps, `+faststart`.
- AAC 192 kbps 48 kHz stereo, chuẩn hoá **-14 LUFS**, true peak -1.5 dB (chuẩn TikTok/YouTube/Facebook).
- Vùng an toàn: chữ quan trọng nằm trong 12%–78% chiều cao, cách lề trái phải ≥ 6% (UI nền tảng che đáy ~20% và cột phải ~12%).

## C. Đăng bài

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
