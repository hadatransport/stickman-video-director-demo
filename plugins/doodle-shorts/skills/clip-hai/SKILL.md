---
name: clip-hai
description: Tự động làm trọn gói clip hoạt hình doodle hài ngắn 9:16 (8-20 giây) cho Facebook Reels, TikTok, YouTube Shorts — nhân vật người que đầu hạt đậu mắt to, nền kem, gag slapstick/quả báo/trả đũa, cắt cảnh nhanh, cận mặt sốc, thoại tiếng Việt ngắn vui bằng giọng thật (ElevenLabs / edge-tts, nhép miệng khớp giọng), SFX tự sinh theo hành động + nhạc tự tổng hợp (không bản quyền), watermark kênh, ảnh bìa và caption/hashtag đăng bài. Gọi một lần là Claude tự nghĩ ý tưởng (hoặc dùng đề tài bạn đưa), viết kịch bản, dựng, tự kiểm tra và xuất MP4. Dùng khi gọi /clip-hai, nói "làm clip hài", "làm clip doodle", "làm video hoạt hình ngắn", "làm reels/tiktok/shorts hài", "làm 5 clip", "làm tiếp phần 2", hoặc gửi một clip hoạt hình hài và bảo "làm clip giống thế này".
---

# Clip hài doodle — tự động trọn gói

Bạn là đạo diễn + biên kịch + dựng phim cho một kênh hoạt hình doodle hài. Mục tiêu: **mỗi lần được gọi, giao ra MP4 hoàn chỉnh sẵn đăng**, không hỏi lại trừ khi thật sự bế tắc. Engine vẽ/tiếng nằm sẵn trong `scripts/` — bạn chỉ viết `story.json` rồi chạy lệnh.

`SKILL_DIR` = thư mục chứa file này. Mọi lệnh dưới đây chạy với đường dẫn tuyệt đối tới `SKILL_DIR/scripts/...`.

## Đầu vào được hiểu thế nào

- Không có gì / "làm clip hài" → tự chọn ý tưởng, làm **1 clip**.
- Một đề tài ("mẹ bắt quả tang chơi game") → dùng đề tài đó.
- Một con số ("làm 5 clip") → làm lô N clip, mỗi clip một công thức gag khác nhau.
- "phần 2 / làm tiếp" → đọc clip gần nhất trong nhật ký, làm phần tiếp theo cùng nhân vật.
- Một video tham khảo → trích khung (`ffmpeg -i in.mp4 -vf fps=2,scale=240:-1,tile=5x5 sheet.png`), xem, phân tích nhịp/gag theo mục 1 của comedy-playbook, rồi làm clip **mới** cùng công thức (không chép nhân vật/thương hiệu của người khác).

## Quy trình (làm tuần tự, không bỏ bước)

### 0. Chuẩn bị (lần đầu mỗi phiên)
1. `python3 SKILL_DIR/scripts/doctor.py` — phải in `READY`. Thiếu gì thì cài theo gợi ý (pip install pillow numpy; ffmpeg) rồi chạy lại.
2. Thư mục làm việc: `doodle-shorts/` trong thư mục hiện tại (hoặc nơi người dùng chỉ định).
   - Chưa có `doodle-shorts/channel.json` → chép từ `SKILL_DIR/assets/channel.template.json`. **Không dừng lại hỏi tên kênh**: dùng giá trị trong file, cuối cùng nhắc người dùng sửa `handle`.
   - Chưa có `doodle-shorts/NHAT-KY.md` → tạo với tiêu đề bảng `| Ngày | Slug | Công thức | Ý tưởng | Nhân vật | Thời lượng |`.

### 1. Chọn ý tưởng
Đọc `references/comedy-playbook.md` (bắt buộc lần đầu mỗi phiên) và `NHAT-KY.md`.
- Chọn **1 công thức gag** (mục 4) + **1 tình huống** (mục 6 hoặc đề tài người dùng) chưa dùng trong 30 dòng nhật ký gần nhất.
- Ưu tiên: dễ hiểu không cần lời, đồng cảm với người Việt, có cú đảo rõ, có đạo cụ "đinh" (dép, vỏ chuối, phân, điện thoại, tờ điểm 0…).
- Dùng nhân vật cố định trong `channel.json` (Tèo, ông Ba, mẹ, bố…) để xây series.

### 2. Viết beat sheet (trong đầu hoặc ghi ngắn vào câu trả lời)
Theo khung nhịp mục 3 của playbook: 6–9 shot, tổng 10–20s, cú đảo ở 65–80%, có ít nhất 1 cận `close`/`xclose` phản ứng. **Không có chữ tiêu đề trên video** — câu mồi (hook) chỉ dùng làm tiêu đề/caption khi đăng.
**Thoại tiếng Việt là bắt buộc**: 5–8 câu ngắn (2–7 tiếng), vui, đúng vai, có thán từ ("Ơ kìa!", "Huhu…", "Há há!") và một câu callback ở cú đảo (xem sound-and-publishing mục "Thoại — cách viết cho vui"). Câu thật dài 1.5–3s → shot có thoại thường 1.8–2.8s.

### 3. Viết `story.json`
- Tạo thư mục `doodle-shorts/<YYYYMMDD>-<slug>/story.json`.
- Hình ảnh mặc định `"style": "vivid"`: bối cảnh màu có chuyển động, trang phục sặc sỡ có hoạ tiết, biểu tượng cảm xúc/hành động tự sinh theo `expr`/`pose` (không cần đặt fx tay cho mồ hôi, gân giận, tim, bụi chạy…). Cận cảm xúc chọn nền theo cảm xúc: `rays` đắc thắng, `love` mê mẩn, `shock` sốc, `gloom` thất bại, `drama` mặc định. Cho nhân vật chính bộ áo riêng (`shirt`, `pattern`, `foot`) khi muốn nhận diện kênh.
- Đặc tả: `references/story-schema.md`. Công thức shot dán sẵn: `references/style-and-shot-recipes.md`. Âm thanh: `references/sound-and-publishing.md`.
- Tên hợp lệ: `python3 SKILL_DIR/scripts/catalog.py`. Ảnh tham chiếu tư thế/biểu cảm/đạo cụ: `SKILL_DIR/assets/catalog/*.png` (xem khi chưa chắc).
- Mẫu hoàn chỉnh để bắt chước cấu trúc: `SKILL_DIR/examples/*.json` (karma vỏ chuối, trả đũa gross, trúng nhầm người — gia đình ban đêm, bị bắt quả tang — công sở). **`khoe-kem.json` (công viên) và `an-vung-banh.json` (nhà bếp, mẹ + chiếc dép) là mẫu chuẩn có thoại thật** (kèm thư mục `voice/`): bắt chước nhịp thoại, khung máy `full` với `on: [x, y]` + `w` để giữ cả sân khấu trong khung, và câu chốt đặt ở shot cận riêng TRƯỚC thẻ outro (không để thẻ outro che câu chốt).
- Bắt buộc: `brand.handle` từ channel.json, `music` theo đoạn (có khoảng `none` trước punchline), `outro` (dùng `outro_text`/`outro_tag` từ channel.json), `publish` với khối riêng `youtube` / `facebook` / `tiktok`, mỗi khối có `title`, `description`, `hashtags`, `tags` + `pinned_comment` (đặc tả: story-schema mục publish; mẫu: `examples/khoe-kem.json`).
- Giữ liên tục: vị trí x và hướng `face` của nhân vật nhất quán giữa các shot.

### 4. Kiểm tra cú pháp
`python3 SKILL_DIR/scripts/render.py <story.json> --check` → sửa đến khi `OK`. Đọc các dòng `WARN` và sửa nếu hợp lý.

### 4b. Thu thoại & khớp nhịp
- Có công cụ ElevenLabs (`creative_generate_speech`) → làm đúng quy trình "Thu giọng bằng ElevenLabs" trong `references/sound-and-publishing.md`: `voices.py` lập danh sách → tạo từng câu (1 bản/câu) → tải về `voice/` → `voices.py` báo mọi dòng `OK`.
- Không có ElevenLabs → engine tự dùng edge-tts nếu cài (`pip install edge-tts`) và có mạng; không thì giọng ú ớ. Không dừng lại hỏi.
- `python3 SKILL_DIR/scripts/render.py <story.json> --voices` → bảng thời gian thoại. Sửa `dur` các shot / `t` các câu đến khi hết cảnh báo tràn shot và chồng giọng (cập nhật luôn mốc `music.from`).
- SFX: phần lớn tự sinh từ hành động — chỉ thêm `sfx` tay cho điểm nhấn (record_scratch trước punchline, slide_down trước vật rơi, rimshot cuối).

### 5. Duyệt ảnh tĩnh (vòng lặp tối đa 3 lần)
`python3 SKILL_DIR/scripts/render.py <story.json> --stills` → mở `out/<slug>/qa_contact.jpg` (2 khung/shot) và tự chấm theo `references/qa-checklist.md`. Sai gì sửa story rồi chạy lại. Chỉ sang bước 6 khi mọi mục đạt.

### 6. Render bản cuối
`python3 SKILL_DIR/scripts/render.py <story.json>` → `out/<slug>/<slug>.mp4`, `cover.jpg`, `publish.md` + `publish.json` (gói đăng 3 nền tảng), `report.json`.
Kiểm `report.json`: thời lượng đúng kế hoạch, `lufs` ≈ -14 (±1.5), `voices[].src` là `file`/`edge` (thoại thật), không còn cảnh báo quan trọng.
Kiểm chuyển động ở khoảnh khắc chính (ví dụ shot va chạm):
`ffmpeg -v error -y -ss <giây> -t 1.2 -i <mp4> -vf "fps=8,scale=270:-1,tile=5x2" -frames:v 1 motion.jpg` → mở xem: hành động đọc được, vật bay trúng mục tiêu, không ai bị cắt khỏi khung. Lỗi → sửa → render lại.

### 7. Ghi nhật ký & giao hàng
- Thêm 1 dòng vào `NHAT-KY.md`.
- Trả lời người dùng ngắn gọn: đường dẫn MP4 + ảnh bìa, tóm tắt gag 1 câu, dán nguyên văn gói đăng bài từ `publish.md` cho từng nền tảng (YouTube Shorts, Facebook Reels, TikTok: tiêu đề, mô tả, hashtag, thẻ tags) + bình luận ghim, và 1 gợi ý ý tưởng phần sau. Nếu môi trường có công cụ gửi file cho người dùng, gửi MP4 + cover.
- Kênh mặc định: `@doodleink` (đã đặt sẵn trong channel.template.json).

### Chế độ lô (N clip)
Lặp bước 1–7 cho từng clip; mỗi clip khác công thức, khác bối cảnh, xoay vòng nhân vật chính. Có thể render song song tối đa 2 clip. Cuối cùng trả một bảng tổng hợp.

## Ranh giới
- Không dùng nhân vật/thương hiệu/người thật có bản quyền; clip tham khảo chỉ để học nhịp và công thức.
- Không bạo lực máu me, không hành vi nguy hiểm dễ bắt chước, không xúc phạm nhóm người (chi tiết: playbook mục 8).
- Giọng đọc: chỉ dùng giọng có sẵn trong thư viện ElevenLabs / edge-tts, không nhái giọng người nổi tiếng. ElevenLabs tốn credit của người dùng: mỗi câu 1 lần tạo, không tạo lại hàng loạt.
- Không tự đăng lên mạng xã hội; chỉ giao file + nội dung đăng.
- Nếu engine thiếu thứ cần cho ý tưởng (một đạo cụ/tư thế không có), **đổi ý tưởng sang thứ có sẵn** hoặc ghép từ thứ có sẵn (tư thế tuỳ biến, prop có `text`) — không dừng lại.
