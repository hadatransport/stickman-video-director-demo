# doodle-shorts — Clip hoạt hình doodle hài tự động (Reels · TikTok · Shorts)

Plugin cho Claude Code. Gọi một lần, Claude tự **nghĩ gag → viết kịch bản + thoại tiếng Việt → thu giọng → vẽ & dựng → nhạc + SFX tự sinh theo hành động → tự kiểm tra → xuất MP4 9:16** kèm ảnh bìa và caption/hashtag cho 3 nền tảng.

![demo](demo/khoe-kem-cover.jpg)

Video mẫu: [`demo/khoe-kem.mp4`](demo/khoe-kem.mp4) (công viên, có thoại thật) · [`demo/an-vung-banh.mp4`](demo/an-vung-banh.mp4) (nhà bếp, có thoại thật) · [`demo/qua-bao-vo-chuoi.mp4`](demo/qua-bao-vo-chuoi.mp4)

## Cài đặt

**Cách 1 — tải file zip lên (Claude Desktop / claude.ai):**

- `doodle-shorts.zip` → mục tải plugin lên (Customize / Plugins → Upload). File có `.claude-plugin/plugin.json` ở gốc.
- Hoặc chỉ skill: `clip-hai.zip` → mục tải skill lên (Settings → Capabilities → Skills → Upload). File có `SKILL.md` ở gốc.

**Cách 1b — Claude Code từ thư mục giải nén:** giải nén `doodle-shorts.zip` vào một thư mục, rồi chạy `claude --plugin-dir <thư-mục>`.

**Cách 2 — từ GitHub:**

```text
/plugin marketplace add hadatransport/stickman-video-director-demo
/plugin install doodle-shorts@stickman-video-director-demo
```

Yêu cầu máy: Python 3.9+ với `pillow` + `numpy`, và `ffmpeg` (có libx264). Kiểm tra:

```bash
python3 plugins/doodle-shorts/skills/clip-hai/scripts/doctor.py
```

## Dùng

```text
/doodle-shorts:clip-hai                       # tự chọn ý tưởng, làm 1 clip
/doodle-shorts:clip-hai mẹ bắt quả tang chơi game
/doodle-shorts:clip-hai làm 5 clip
/doodle-shorts:clip-hai làm phần 2
```

Hoặc chỉ cần nói: "làm clip hài", "làm reels hoạt hình", gửi một clip và bảo "làm giống thế này".

Kết quả nằm trong `doodle-shorts/<ngày>-<slug>/out/<slug>/`:

| File | Nội dung |
|---|---|
| `<slug>.mp4` | 1080×1920, 24fps, H.264 + AAC, -14 LUFS — đăng thẳng |
| `cover.jpg` | ảnh bìa (khoảnh khắc biểu cảm mạnh nhất) |
| `publish.md` / `publish.json` | gói đăng riêng cho **YouTube Shorts, Facebook Reels, TikTok**: tiêu đề, mô tả, hashtag, thẻ tags + bình luận ghim |
| `qa_contact.jpg` | tờ duyệt hình (2 khung mỗi cảnh) |
| `report.json` | thời lượng, loudness, cảnh báo |

## Thoại tiếng Việt (giọng thật)

Mỗi câu `say` trong kịch bản được đọc bằng giọng thật, miệng nhân vật nhép theo âm lượng giọng:

1. **ElevenLabs** (đẹp nhất): nếu Claude của bạn có connector ElevenLabs, Claude tự tạo từng câu (≈ 30–50 credit/câu; gói miễn phí ~25 clip/tháng). Giọng gán cho từng nhân vật ở `channel.json > voices`.
2. **edge-tts** (miễn phí, cần internet): `pip install edge-tts` — giọng Microsoft HoaiMy / NamMinh.
3. Không có cả hai → giọng "ú ớ" hoạt hình theo thanh điệu tiếng Việt.

SFX: tự sinh từ hành động trong kịch bản (bước chân theo nhịp chân, trượt, ngã, nhảy, ném, vật bay/chạm, chó sủa, chim vỗ cánh, cắt cận, rung máy…), có reverb và ducking nhạc dưới thoại.

Lần đầu Claude tạo `doodle-shorts/channel.json` — sửa `handle` thành tên kênh của bạn (dùng cho watermark + lời kêu gọi theo dõi) và tuỳ chỉnh dàn nhân vật cố định. `NHAT-KY.md` ghi lại các clip đã làm để không lặp đề tài.

## Hình ảnh sặc sỡ (style `vivid`, mặc định)

- Bối cảnh màu rõ ràng và luôn chuyển động: mặt trời xoay tia, mây trôi, lá rơi, cỏ đung đưa, sóng biển, đèn giao thông đổi màu, khói bếp, sao nhấp nháy, rèm cửa bay, đồng hồ chạy.
- Trang phục nổi bật, hài hước: áo màu có hoạ tiết (sọc, chấm bi, sao, hoa), quần và giày tương phản, má hồng. Mỗi preset có bộ màu riêng.
- Biểu tượng cảm xúc tự động: gân giận + hơi nóng, giọt mồ hôi, tim bay, vạch u ám, lấp lánh, gai sốc, sao chóng mặt, vệt tốc độ + bụi khi chạy, bụi khi ngã.
- Chuyển động: tư thế đổi có độ nảy, máy quay đẩy vào và trôi nhẹ; nền cận mới `rays`, `love`, `shock`, `gloom`.
- Muốn kiểu tối giản cũ: `"style": "classic"` trong story.

## Bên trong

- `skills/clip-hai/SKILL.md` — quy trình tự động 7 bước.
- `references/` — sổ tay gag (16 công thức, 100 ý tưởng Việt, mẫu tiêu đề/caption), đặc tả story JSON, công thức dựng shot, âm thanh & đăng bài, checklist QA.
- `scripts/doodle/` — engine vẽ thuần Pillow (16 kiểu nhân vật, 51 tư thế, 31 biểu cảm, 51 đạo cụ, 29 hiệu ứng, 11 bối cảnh, camera cận/rộng/rung) và engine âm thanh thuần numpy (58 SFX nhiều lớp + SFX tự động theo hành động, 23 tiếng người, thoại thật ElevenLabs/edge-tts có nhép miệng, giọng "ú ớ" dự phòng, 10 mood nhạc). **Không dùng tài nguyên có bản quyền** → kiếm tiền an toàn.
- `examples/` — 6 kịch bản mẫu hoàn chỉnh (`khoe-kem.json` và `an-vung-banh.json` có sẵn thoại thật trong `examples/voice/`).

Render trực tiếp một kịch bản:

```bash
python3 skills/clip-hai/scripts/render.py story.json            # bản cuối
python3 skills/clip-hai/scripts/render.py story.json --stills   # chỉ tờ duyệt hình
python3 skills/clip-hai/scripts/render.py story.json --voices   # bảng thời gian thoại
python3 skills/clip-hai/scripts/voices.py story.json            # danh sách câu cần thu (ElevenLabs)
python3 skills/clip-hai/scripts/catalog.py                      # danh sách tên hợp lệ
```
