# Checklist tự duyệt (dùng ở bước 5 và 6)

Chấm từng mục trên `qa_contact.jpg` (và ảnh chuyển động ở bước 6). Mục nào trượt → sửa story → render lại.

## Kịch bản
- [ ] Khung đầu tiên đã có chuyện xảy ra (không cảnh trống, không đi bộ vô định).
- [ ] Xem hình không cần đọc chữ vẫn hiểu gag.
- [ ] Có cú đảo rõ ràng ở 65–80% thời lượng.
- [ ] Có ít nhất 1 cận mặt phản ứng (`close`/`xclose`).
- [ ] Tổng 8–20s; không shot nào > 2.5s (trừ shot kết ≤ 2.6s).
- [ ] Không trùng đề tài 30 clip gần nhất trong NHAT-KY.

## Hình
- [ ] Mọi nhân vật quan trọng nằm trọn trong khung (không bị cắt đầu/chân trong wide/full).
- [ ] Không có chữ tiêu đề trên video; mặt nhân vật không bị bong bóng hay watermark che.
- [ ] Hai nhân vật không chồng lên nhau (trừ ghost), hướng nhìn đúng về phía nhau khi tương tác.
- [ ] Đạo cụ ở đúng tay / đúng chỗ; vật bay xuất phát từ tay và kết thúc ở mục tiêu.
- [ ] Biểu cảm khớp cảm xúc từng beat (không cười khi đang bị đánh, trừ chủ ý).
- [ ] Liên tục giữa các shot: vị trí, hướng, đạo cụ đang cầm, trạng thái (đang nằm thì shot sau vẫn nằm).
- [ ] Bong bóng ≤ 2 dòng; chữ tiếng Việt hiển thị đủ dấu.
- [ ] Watermark kênh hiển thị đúng handle.
- [ ] Ảnh bìa (`cover.jpg`) là khoảnh khắc biểu cảm mạnh, đọc được ở kích thước nhỏ.

## Tiếng (đọc từ story + report)
- [ ] Mỗi va chạm/cắt cận có SFX.
- [ ] Có khoảng nhạc `none` trước punchline; nhạc không im quá 1.2s liên tục mà không có SFX/giọng.
- [ ] Có thoại tiếng Việt ngắn, vui (`say`) ở ít nhất 3 beat; có câu đắc thắng/callback ở cú đảo.
- [ ] `render.py --voices`: mọi câu `src` = file/edge (không phải gibberish) nếu có ElevenLabs/mạng; không cảnh báo tràn shot/chồng giọng.
- [ ] Bong bóng thoại không che mặt nhân vật khác (engine tự né — kiểm lại khi 3+ nhân vật).
- [ ] `report.json` → `lufs` trong khoảng -15.5 … -12.5.

## Gói đăng
- [ ] `publish.youtube/facebook/tiktok` đều có title + description + hashtags + tags riêng, giọng văn hợp từng nền tảng (YouTube kể chuyện + câu hỏi; Facebook câu hài + kêu gọi tag bạn; TikTok ngắn ≤ 150 ký tự).
- [ ] Tiêu đề hé lộ một nửa (câu mồi), có emoji, không kể kết thúc.
- [ ] 8–15 tags/từ khoá tiếng Việt có dấu đúng chủ đề; `--publish` không còn cảnh báo.
- [ ] `pinned_comment` là câu hỏi 2 lựa chọn.
