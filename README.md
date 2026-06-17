# Hướng dẫn đưa bot lên Telegram - làm theo đúng thứ tự

Có 4 việc cần làm: (1) tạo bot trên Telegram, (2) lấy API key của Claude,
(3) đưa code lên GitHub, (4) deploy code lên Render. Mỗi việc dưới 5 phút.

---

## Bước 1: Tạo bot Telegram, lấy Token

1. Mở Telegram, tìm tài khoản tên **BotFather** (có dấu tick xanh).
2. Gửi lệnh `/newbot`.
3. Đặt tên hiển thị cho bot (ví dụ: "Bạn học tiếng Trung").
4. Đặt username cho bot, phải kết thúc bằng `bot` (ví dụ: `hoctiengtrung_duy_bot`).
5. BotFather sẽ trả về một đoạn token dạng:
   `7123456789:AAExampleTokenKhongPhaiThatXYZ`
   **Lưu lại đoạn này** - đây là `TELEGRAM_BOT_TOKEN`.

## Bước 2: Lấy API Key của Gemini (miễn phí, không cần thẻ)

1. Vào https://aistudio.google.com, đăng nhập bằng tài khoản Google (Gmail).
2. Bấm **Get API key** ở menu bên trái.
3. Bấm **Create API key**, copy lại đoạn key (dạng bắt đầu bằng `AIza...`).
   Đây là `GEMINI_API_KEY`.
4. Không cần nhập thẻ thanh toán, không mất phí. Free tier cho khoảng
   1.000-1.500 lượt gọi/ngày, dùng cho một người là quá đủ.

## Bước 3: Đưa code lên GitHub

1. Vào https://github.com, tạo tài khoản nếu chưa có.
2. Bấm **New repository**, đặt tên (ví dụ `bot-hoc-tieng-trung`), chọn
   **Public** hoặc **Private** đều được, bấm **Create repository**.
3. Trong trang repo vừa tạo, bấm **uploading an existing file**.
4. Kéo cả 3 file `bot.py`, `requirements.txt`, `README.md` vào, bấm
   **Commit changes**.

## Bước 4: Deploy lên Render

1. Vào https://render.com, đăng ký bằng tài khoản GitHub ở bước 3.
2. Bấm **New** > **Web Service**.
3. Chọn repo `bot-hoc-tieng-trung` vừa tạo.
4. Điền:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
   - **Instance Type**: Free
5. Trước khi bấm Deploy, kéo xuống mục **Environment Variables**, thêm:
   - `TELEGRAM_BOT_TOKEN` = token ở Bước 1
   - `GEMINI_API_KEY` = key ở Bước 2
   - `WEBHOOK_URL` = điền tạm bất kỳ giá trị gì (vd `https://placeholder.com`),
     **sẽ sửa lại ở bước 6**
6. Bấm **Create Web Service**, đợi Render build xong (1-2 phút).
7. Sau khi deploy xong, Render hiện cho anh một địa chỉ dạng
   `https://bot-hoc-tieng-trung.onrender.com` - copy lại địa chỉ này.
8. Vào lại **Environment**, sửa biến `WEBHOOK_URL` thành đúng địa chỉ vừa
   copy (không có dấu `/` ở cuối), bấm **Save Changes**. Render sẽ tự
   deploy lại lần 2 - đợi xong là bot hoạt động.

## Bước 5: Dùng thử

Mở Telegram, tìm đúng username bot đã tạo ở Bước 1, gửi `/start`.

Các lệnh có sẵn:
- `/tra <từ hoặc câu>` - tra từ vựng hoặc dịch câu, ví dụ `/tra 你好`
- `/nguphap <cấu trúc>` - giải thích ngữ pháp, ví dụ `/nguphap 把`
- `/chat` - vào chế độ hội thoại luyện nói, sau đó gõ chuyện bình thường
- `/reset` - xoá lịch sử hội thoại hiện tại

---

## Vài điều cần biết khi dùng bản miễn phí này

- **Bot có thể "ngủ"**: Render free tier tự tắt bot sau 15 phút không ai
  dùng. Tin nhắn đầu tiên sau đó sẽ load chậm khoảng 30-60 giây, các tin
  sau bình thường. Không mất dữ liệu hay phí gì, chỉ chậm lần đầu.
- **Lịch sử chat lưu tạm trong RAM**: nếu Render khởi động lại bot (do
  ngủ rồi dậy, hoặc anh deploy lại code), lịch sử hội thoại sẽ mất, phải
  `/chat` lại từ đầu. Đủ dùng cho luyện tập cá nhân; nếu sau này cần lưu
  lâu dài, có thể nâng cấp thêm.
- **Quota miễn phí theo ngày**: free tier của Gemini reset vào nửa đêm
  giờ Mỹ (khoảng giữa trưa giờ Việt Nam). Một người dùng bình thường
  không bao giờ chạm tới giới hạn này, chỉ cần biết để không bất ngờ
  nếu thấy bot báo lỗi vào đúng lúc đang dùng rất nhiều.
- **Đổi model**: trong `bot.py` có dòng `MODEL = "gemini-2.5-flash"` -
  đây là model miễn phí, đủ tốt cho dùng hàng ngày. Nếu cần quota cao
  hơn (đổi lại câu trả lời đơn giản hơn), đổi thành
  `"gemini-2.5-flash-lite"`.
- **Hoàn toàn miễn phí**: dùng Gemini API free tier thì anh không tốn
  một đồng nào để chạy bot này, kể cả dùng lâu dài. Đánh đổi là chất
  lượng giải thích ngữ pháp tinh tế đôi khi không sắc bén bằng các
  model trả phí cao cấp hơn - nhưng đủ tốt cho việc học hàng ngày.
