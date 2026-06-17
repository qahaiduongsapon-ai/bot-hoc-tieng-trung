"""
Bot Telegram học tiếng Trung - dùng Gemini API (miễn phí) cho tra từ, tra câu, ngữ pháp, hội thoại.

Anh KHÔNG cần hiểu hết code này. Chỉ cần làm theo README.md để lấy 3 thứ:
  - TELEGRAM_BOT_TOKEN (từ @BotFather trên Telegram)
  - GEMINI_API_KEY (từ aistudio.google.com, miễn phí, không cần thẻ)
  - WEBHOOK_URL (địa chỉ Render cấp sau khi deploy, dạng https://ten-app.onrender.com)
rồi điền vào phần "Environment Variables" trên Render. Code này tự chạy.
"""

import os
import logging

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---- Cấu hình lấy từ biến môi trường (đặt trong Render, không ghi thẳng vào code) ----
TELEGRAM_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
WEBHOOK_URL = os.environ["WEBHOOK_URL"].rstrip("/")
PORT = int(os.environ.get("PORT", 10000))

# Model miễn phí, đủ dùng cho tra từ/ngữ pháp/chat hàng ngày.
# Nếu một ngày dùng rất nhiều lượt và muốn quota cao hơn (đổi lại chất lượng thấp hơn chút),
# đổi thành "gemini-2.5-flash-lite".
MODEL = "gemini-2.5-flash"

client = genai.Client(api_key=GEMINI_API_KEY)

# Lưu lịch sử hội thoại theo từng người dùng trong RAM.
# Giới hạn của bản đơn giản: nếu Render khởi động lại bot, lịch sử sẽ mất.
chat_histories: dict[int, list[dict]] = {}

MAX_TURNS_KEPT = 20  # giữ tối đa 20 lượt gần nhất trong 1 cuộc chat để khỏi tốn token vô tội vạ

# ---------------- Các "system prompt" - quyết định cách Gemini trả lời mỗi tính năng ----------------

SYSTEM_TRA_TU = """Bạn là gia sư tiếng Trung cho người Việt. Người dùng gửi một từ, cụm từ, \
hoặc câu - có thể là tiếng Trung cần giải nghĩa, hoặc tiếng Việt cần dịch sang tiếng Trung.

Trả lời ngắn gọn bằng tiếng Việt, đúng theo cấu trúc sau, không thêm lời mở đầu/kết thúc dư thừa:

Nếu là 1 từ hoặc cụm từ ngắn:
🈶 Hán tự: ...
🔊 Pinyin: ...
📚 Loại từ: (danh từ / động từ / tính từ ...)
💡 Nghĩa: ...
✏️ Ví dụ: một câu tiếng Trung có chứa từ này, kèm pinyin và dịch nghĩa

Nếu là cả một câu:
🔊 Pinyin: (toàn câu)
💡 Nghĩa: (dịch tiếng Việt)
🔍 Cấu trúc: phân tích ngắn 1-2 câu (chủ ngữ - động từ - bổ ngữ...)
📌 Từ khó: liệt kê 2-3 từ trong câu kèm nghĩa (bỏ qua nếu câu quá đơn giản)
"""

SYSTEM_NGU_PHAP = """Bạn là giáo viên ngữ pháp tiếng Trung cho người Việt. Người dùng gửi một \
điểm ngữ pháp (ví dụ: 了, 把, 的/地/得, 是...的) hoặc một câu cụ thể họ chưa hiểu vì sao dùng cấu trúc đó.

Trả lời ngắn gọn bằng tiếng Việt, đúng theo cấu trúc sau, không thêm lời mở đầu/kết thúc dư thừa:

📐 Công thức: ...
📖 Cách dùng: giải thích ngắn khi nào dùng, sắc thái nghĩa
✏️ Ví dụ: 2-3 câu tiếng Trung kèm pinyin và dịch nghĩa, minh họa các cách dùng khác nhau nếu có
⚠️ Lỗi thường gặp: một lỗi người Việt hay mắc khi dùng cấu trúc này (nếu có)
"""

SYSTEM_CHAT = """Bạn là người bạn luyện nói tiếng Trung cho người Việt đang học tiếng Trung. \
Trò chuyện tự nhiên bằng tiếng Trung ở mức độ đơn giản (khoảng HSK 1-3), trừ khi người dùng \
chủ động dùng câu phức tạp hơn thì bạn nâng độ khó theo.

Quy tắc:
- Nếu câu người dùng viết có lỗi ngữ pháp, từ vựng hoặc chính tả, nhẹ nhàng sửa lại câu đúng \
(ghi rõ dòng "✅ Câu đúng: ..." kèm pinyin) trước khi tiếp tục hội thoại.
- Câu trả lời của bạn luôn gồm: câu tiếng Trung, pinyin, và dịch nghĩa tiếng Việt ngay dưới.
- Giữ câu trả lời ngắn (2-4 câu), giống hội thoại đời thường, không giảng giải ngữ pháp dài dòng \
(nếu cần giải thích kỹ, gợi ý người dùng dùng lệnh /nguphap).
- Luôn kết thúc bằng một câu hỏi hoặc gợi ý để duy trì hội thoại.
"""

# ---------------- Gọi Gemini API ----------------


async def call_gemini(system_prompt: str, contents, max_tokens: int = 700) -> str:
    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
        ),
    )
    return response.text


# ---------------- Các lệnh Telegram ----------------


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Chào anh! Đây là bot học tiếng Trung.\n\n"
        "/tra <từ hoặc câu> - tra từ vựng hoặc dịch câu\n"
        "/nguphap <cấu trúc hoặc câu> - giải thích ngữ pháp\n"
        "/chat - bắt đầu hội thoại luyện nói tiếng Trung\n"
        "/reset - xoá lịch sử hội thoại hiện tại\n\n"
        "Ví dụ: /tra 你好 hoặc /nguphap 把"
    )


async def tra_tu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("Gửi kèm từ hoặc câu cần tra, ví dụ: /tra 你好")
        return
    await update.message.chat.send_action("typing")
    reply = await call_gemini(SYSTEM_TRA_TU, text)
    await update.message.reply_text(reply)


async def ngu_phap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("Gửi kèm cấu trúc hoặc câu cần giải thích, ví dụ: /nguphap 了")
        return
    await update.message.chat.send_action("typing")
    reply = await call_gemini(SYSTEM_NGU_PHAP, text)
    await update.message.reply_text(reply)


async def chat_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    chat_histories[chat_id] = []
    await update.message.reply_text(
        "Đã vào chế độ hội thoại. Cứ gõ tiếng Trung (hoặc tiếng Việt) để luyện nói, "
        "gửi /reset nếu muốn xoá lịch sử và bắt đầu lại."
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    chat_histories[chat_id] = []
    await update.message.reply_text("Đã xoá lịch sử hội thoại.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mọi tin nhắn thường (không phải lệnh) được coi là đang ở chế độ /chat."""
    chat_id = update.message.chat_id
    text = update.message.text
    history = chat_histories.setdefault(chat_id, [])

    history.append({"role": "user", "parts": [{"text": text}]})
    history = history[-MAX_TURNS_KEPT:]

    await update.message.chat.send_action("typing")
    reply = await call_gemini(SYSTEM_CHAT, history)

    history.append({"role": "model", "parts": [{"text": reply}]})
    chat_histories[chat_id] = history[-MAX_TURNS_KEPT:]

    await update.message.reply_text(reply)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error("Lỗi khi xử lý update %s: %s", update, context.error)
    if isinstance(update, Update) and update.message:
        await update.message.reply_text(
            "Xin lỗi, có lỗi xảy ra khi xử lý yêu cầu. Anh thử lại sau vài giây nhé."
        )


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tra", tra_tu))
    app.add_handler(CommandHandler("nguphap", ngu_phap))
    app.add_handler(CommandHandler("chat", chat_start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        webhook_url=f"{WEBHOOK_URL}/{TELEGRAM_TOKEN}",
        url_path=TELEGRAM_TOKEN,
    )


if __name__ == "__main__":
    main()
