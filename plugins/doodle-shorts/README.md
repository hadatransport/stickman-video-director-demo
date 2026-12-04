# doodle-shorts — Clip hoạt hình doodle hài tự động (Reels · TikTok · Shorts)

Plugin cho Claude Code. Gọi một lần, Claude tự **nghĩ gag → viết kịch bản → vẽ & dựng → lồng nhạc/SFX/giọng → tự kiểm tra → xuất MP4 9:16** kèm ảnh bìa và caption/hashtag cho 3 nền tảng.

![demo](demo/qua-bao-vo-chuoi-cover.jpg)

Video mẫu: [`demo/qua-bao-vo-chuoi.mp4`](demo/qua-bao-vo-chuoi.mp4)

## Cài đặt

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
| `publish.md` | tiêu đề, caption, hashtag, bình luận ghim cho TikTok / Facebook / YouTube |
| `qa_contact.jpg` | tờ duyệt hình (2 khung mỗi cảnh) |
| `report.json` | thời lượng, loudness, cảnh báo |

Lần đầu Claude tạo `doodle-shorts/channel.json` — sửa `handle` thành tên kênh của bạn (dùng cho watermark + lời kêu gọi theo dõi) và tuỳ chỉnh dàn nhân vật cố định. `NHAT-KY.md` ghi lại các clip đã làm để không lặp đề tài.

## Bên trong

- `skills/clip-hai/SKILL.md` — quy trình tự động 7 bước.
- `references/` — sổ tay gag (16 công thức, 100 ý tưởng Việt, mẫu hook/tiêu đề), đặc tả story JSON, công thức dựng shot, âm thanh & đăng bài, checklist QA.
- `scripts/doodle/` — engine vẽ thuần Pillow (16 kiểu nhân vật, 51 tư thế, 31 biểu cảm, 51 đạo cụ, 29 hiệu ứng, 11 bối cảnh, camera cận/rộng/rung) và engine âm thanh thuần numpy (44 SFX, 23 tiếng người, giọng "ú ớ" theo thanh điệu tiếng Việt, 10 mood nhạc). **Không dùng tài nguyên có bản quyền** → kiếm tiền an toàn.
- `examples/` — 4 kịch bản mẫu hoàn chỉnh.

Render trực tiếp một kịch bản:

```bash
python3 skills/clip-hai/scripts/render.py story.json            # bản cuối
python3 skills/clip-hai/scripts/render.py story.json --stills   # chỉ tờ duyệt hình
python3 skills/clip-hai/scripts/catalog.py                      # danh sách tên hợp lệ
```
