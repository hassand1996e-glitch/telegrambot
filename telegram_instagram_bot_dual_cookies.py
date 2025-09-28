import os
import asyncio
import tempfile
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = "8316243305:AAFX5YRFbYrODCRAEXyxr2bEerHS1rzM3Ps"
COOKIES_FILE = r"C:\Users\dboukh\Documents\cookies.txt"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Send me a link from Instagram, TikTok, Facebook, or YouTube and I will download the video for you!"
    )

async def download_video(url: str, chat_id: int, temp_dir: str):
    """Download video using yt-dlp asynchronously."""
    # Base command
    cmd = [
        "python", "-m", "yt_dlp",
        "--quiet",
        "--no-playlist",
        "--format", "bestvideo+bestaudio/best",
        "-o", os.path.join(temp_dir, f"{chat_id}_%(title)s.%(ext)s")
    ]

    # Add cookies for Instagram/Facebook
    if "instagram.com" in url or "facebook.com" in url:
        cmd += ["--cookies-from-browser", "chrome", url]

    else:
        cmd += [url]

    # Run yt-dlp
    process = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    stdout, stderr = await process.communicate()

    # Fallback to cookies.txt if Chrome fails
    if stderr and b"Could not copy Chrome cookie database" in stderr:
        cmd = [
            "python", "-m", "yt_dlp",
            "--quiet",
            "--no-playlist",
            "--format", "bestvideo+bestaudio/best",
            "--cookies", COOKIES_FILE,
            "-o", os.path.join(temp_dir, f"{chat_id}_%(title)s.%(ext)s"),
            url
        ]
        process = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, stderr = await process.communicate()

    # Return downloaded file path
    for f in os.listdir(temp_dir):
        if f.startswith(str(chat_id)) and f.endswith((".mp4", ".webm", ".mkv")):
            return os.path.join(temp_dir, f)
    return None

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    chat_id = update.message.chat_id
    await update.message.reply_text(f"⏳ Downloading: {url} ...")

    # Create temporary directory for this user
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = await download_video(url, chat_id, temp_dir)

        if video_path and os.path.exists(video_path):
            # Upload as video if under Telegram limit, else as document
            max_video_size = 50 * 1024 * 1024  # 50 MB
            if os.path.getsize(video_path) <= max_video_size:
                await context.bot.send_video(chat_id=chat_id, video=open(video_path, "rb"))
            else:
                await context.bot.send_document(chat_id=chat_id, document=open(video_path, "rb"))
            os.remove(video_path)
        else:
            await update.message.reply_text(
                "❌ Could not download the video. It may be private, age-restricted, or unavailable."
            )

# Build and run bot
app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("🤖 Multi-platform async bot is running...")
app.run_polling()
