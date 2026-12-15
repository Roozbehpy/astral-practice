"""Astral Practice — Telegram bot.

A persistent keyboard opens the Mini App Creator, builds the chosen mix,
resends the last practice, sets night and morning reminders, keeps a dream
journal, and switches between Farsi and English.
"""
import asyncio
import hashlib
import re
import json
import logging
import os
from datetime import date, datetime, time as dtime, timedelta, timezone
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    MenuButtonCommands,
    ReplyKeyboardMarkup,
    Update,
    WebAppInfo,
)
from telegram.error import Forbidden, TimedOut
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PicklePersistence,
    filters,
)
from telegram.request import HTTPXRequest

from texts import BUTTONS, DEFAULT_LANG, DREAM_EMOJI, DREAM_KEYS, button, date_label, digits, text, track_title

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))
DATA_DIR = os.path.join(BASE_DIR, "data")
COVER_PATH = os.path.join(BASE_DIR, "docs", "assets", "cover.jpg")
COVER_THUMB_PATH = os.path.join(BASE_DIR, "docs", "assets", "cover-thumb.jpg")
MORNING_PATH = os.path.join(BASE_DIR, "output", "Morning Retrospection.mp3")
FULL_MEDITATION_PATH = os.path.join(BASE_DIR, "output", "Full Astral Meditation.mp3")
# Time zone for reminders until a student's phone reports its own (via the Mini App).
DEFAULT_TZ = os.environ.get("DEFAULT_TZ", "Asia/Tehran").strip() or "Asia/Tehran"
# Telegram user ids allowed to use /stats (comma separated).
ADMIN_IDS = {int(x) for x in os.environ.get("ADMIN_IDS", "").replace(" ", "").split(",") if x.isdigit()}

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("astral_practice")

CREATE = "create"
RESET = "reset"
UNDO = "undo"
AUDIO_PREFIX = "add:"
PREVIEW_PREFIX = "preview:"
REMOVE_PREFIX = "remove:"
FADE_PREFIX = "fade:"
GENERATED_AUDIO_NAMES = {"custom-practice.mp3", "astral-practice.mp3", "fa-ra-on-with-crickets.mp3"}
MAX_TRACKS = 8
MAX_ESTIMATED_MINUTES = 90
END_FADE_SECONDS = 180


# Tracks renamed since practices were saved: old file name -> new file name.
RENAMED = {
    "Sleep 1 - Relaxation and Supplication.mp3": "Relaxation and Supplication.mp3",
    "Sleep 2 - Ham-Sah.mp3": "Ham-Sah(long).mp3",
    "Astral 2 - Ham-Sah (short).mp3": "Ham-Sah (short).mp3",
    "Astral 3 - Deepening.mp3": "Deepening.mp3",
    "Before Sleep.mp3": "reminding_before_sleep.mp3",
}


def audio_path(audio_dir: str, name: str) -> str:
    """Path of a track named relative to audio/ (e.g. "Prayers/x.mp3"); never outside it."""
    root = os.path.realpath(audio_dir)
    path = os.path.realpath(os.path.join(root, str(name)))
    hidden = any(part.startswith(".") for part in os.path.relpath(path, root).split(os.sep))
    if os.path.commonpath([root, path]) != root or hidden:
        raise FileNotFoundError(f"Missing track: {name}")
    if not os.path.isfile(path):
        # Moved to another folder (e.g. a practice saved before the move): find it by file name.
        filename = os.path.basename(path)
        filename = RENAMED.get(filename, filename)
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            if filename in files:
                return os.path.join(folder, filename)
    return path


def audio_files(base_dir: str) -> list[str]:
    audio_dir = os.path.join(base_dir, "audio")
    if not os.path.isdir(audio_dir):
        return []
    return sorted(
        (
            name for name in os.listdir(audio_dir)
            if name.lower().endswith(".mp3") and name not in GENERATED_AUDIO_NAMES
        ),
        key=str.lower,
    )


def selection_text(selected: list[str]) -> str:
    if not selected:
        return "No tracks selected."
    return "Your sequence:\n" + "\n".join(
        f"{position}. {os.path.splitext(name)[0]}"
        for position, name in enumerate(selected, start=1)
    )


def practice_keyboard(base_dir: str, selected: list[str] | None = None) -> InlineKeyboardMarkup:
    files = audio_files(base_dir)
    rows = []

    for index, name in enumerate(files):
        label = os.path.splitext(name)[0]
        rows.append([
            InlineKeyboardButton(f"▶ {label}", callback_data=f"{PREVIEW_PREFIX}{index}"),
            InlineKeyboardButton("＋ Add", callback_data=f"{AUDIO_PREFIX}{index}"),
        ])

    selected = selected or []
    for position, name in enumerate(selected, start=1):
        label = os.path.splitext(name)[0]
        rows.append([InlineKeyboardButton(
            f"Remove {position}: {label}",
            callback_data=f"{REMOVE_PREFIX}{position - 1}",
        )])

    rows.append([
        InlineKeyboardButton("↶ Undo", callback_data=UNDO),
        InlineKeyboardButton("🔄 Reset", callback_data=RESET),
    ])
    rows.append([
        InlineKeyboardButton("Overlap: None", callback_data=f"{FADE_PREFIX}0"),
        InlineKeyboardButton("30 sec", callback_data=f"{FADE_PREFIX}30"),
        InlineKeyboardButton("2 min", callback_data=f"{FADE_PREFIX}120"),
    ])
    rows.append([InlineKeyboardButton("✨ Create", callback_data=CREATE)])
    return InlineKeyboardMarkup(rows)


def user_lang(context: ContextTypes.DEFAULT_TYPE) -> str:
    return context.user_data.get("lang", DEFAULT_LANG)


def user_tz(context_or_data) -> ZoneInfo:
    data = context_or_data if isinstance(context_or_data, dict) else context_or_data.user_data
    try:
        return ZoneInfo(data.get("tz") or DEFAULT_TZ)
    except Exception:
        return ZoneInfo(DEFAULT_TZ)


def main_keyboard(lang: str = DEFAULT_LANG):
    """The keyboard that always stays at the bottom of the chat, so nobody has to type."""
    mini_app_url = os.environ.get("MINI_APP_URL", "").strip()
    if not mini_app_url.startswith("https://"):
        return InlineKeyboardMarkup([[
            InlineKeyboardButton("Practice Creator unavailable", callback_data="creator_unavailable")
        ]])
    separator = "&" if "?" in mini_app_url else "?"
    # Must be a reply-keyboard button: Telegram.WebApp.sendData() only works
    # for Mini Apps launched from a KeyboardButton, not an inline button.
    return ReplyKeyboardMarkup(
        [
            # Telegram offers only blue, green or red buttons; green stands out most.
            [KeyboardButton(button("open", lang), web_app=WebAppInfo(url=f"{mini_app_url}{separator}lang={lang}"),
                            style="success")],
            [KeyboardButton(button("last", lang)), KeyboardButton(button("full", lang))],
            [KeyboardButton(button("remind", lang)), KeyboardButton(button("journal", lang)),
             KeyboardButton(button("lang", lang))],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def ready_keyboard(lang: str = DEFAULT_LANG) -> ReplyKeyboardMarkup:
    """Shown when a practice comes back from the Mini App: make it, or cancel."""
    return ReplyKeyboardMarkup(
        [[KeyboardButton(button("create", lang), style="primary")], [KeyboardButton(button("cancel", lang))]],
        resize_keyboard=True,
        is_persistent=True,
    )


def button_filter(key: str):
    """Matches the button's text in either language."""
    options = "|".join(re.escape(label) for label in BUTTONS[key].values())
    return filters.TEXT & filters.Regex(f"^({options})$")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = user_lang(context)
    context.user_data["lang"] = lang
    context.user_data.setdefault("first_seen", datetime.now(timezone.utc).isoformat())
    caption = text("welcome", lang)
    keyboard = main_keyboard(lang)
    cover_id = context.bot_data.get("cover_file_id")
    if cover_id:
        await update.message.reply_photo(cover_id, caption=caption, reply_markup=keyboard)
        return
    with open(COVER_PATH, "rb") as cover:
        sent = await update.message.reply_photo(cover, caption=caption, reply_markup=keyboard)
    context.bot_data["cover_file_id"] = sent.photo[-1].file_id


async def on_any_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Any other message just brings the buttons back."""
    lang = user_lang(context)
    await update.message.reply_text(text("use_buttons", lang), reply_markup=main_keyboard(lang))


async def on_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/menu, also in Telegram's ☰ Menu button: brings the keyboard back."""
    lang = user_lang(context)
    await update.message.reply_text(text("menu_back", lang), reply_markup=main_keyboard(lang))


async def on_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = "en" if user_lang(context) == "fa" else "fa"
    context.user_data["lang"] = lang
    await update.message.reply_text(text("lang_set", lang), reply_markup=main_keyboard(lang))


async def post_init(app: Application) -> None:
    app.create_task(measure_all_loudness())
    # Shown before a new user presses Start, and in the bot's profile.
    await app.bot.set_my_description(
        "Build your own astral practice audio: relaxation, Ham-Sah, prayers, mantras and nature sounds.\n\n"
        "Tap Start below. Everything else is done with buttons, no typing needed."
    )
    await app.bot.set_my_short_description("Build your own astral practice audio with buttons, no typing.")
    await app.bot.set_my_description(
        "تمرین آسترال خودتان را بسازید: آرام‌سازی، هام‌ساه، دعا، مانترا و صداهای طبیعت.\n\n"
        "«شروع» را بزنید. بقیهٔ کارها با دکمه است؛ لازم نیست چیزی بنویسید.",
        language_code="fa",
    )
    await app.bot.set_my_short_description(
        "تمرین آسترال خودتان را با چند دکمه بسازید؛ بدون نوشتن.", language_code="fa"
    )
    # Telegram's ☰ Menu button next to the text box lists these: one tap brings
    # the main keyboard back if it was ever closed.
    await app.bot.set_my_commands([BotCommand("menu", "🏠 Main menu"), BotCommand("start", "🌙 Start again")])
    await app.bot.set_my_commands([BotCommand("menu", "🏠 منوی اصلی"), BotCommand("start", "🌙 شروع دوباره")],
                                  language_code="fa")
    await app.bot.set_chat_menu_button(menu_button=MenuButtonCommands())
    # Jobs are not saved between restarts: schedule everyone's reminders again.
    for user_id, data in app.user_data.items():
        schedule_reminders(app, user_id, data)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.error("Telegram update failed", exc_info=context.error)


async def on_audio_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    files = audio_files(base_dir)
    try:
        index = int(query.data.removeprefix(AUDIO_PREFIX))
        name = files[index]
    except (TypeError, ValueError, IndexError):
        await query.answer("That audio button is no longer available.", show_alert=True)
        return

    selected = context.user_data.setdefault("selected_audio", [])
    if len(selected) >= MAX_TRACKS:
        await query.answer(f"Maximum of {MAX_TRACKS} tracks allowed", show_alert=True)
        return
    selected.append(name)
    await query.message.edit_text(
        f"Added: {os.path.splitext(name)[0]}\n\n{selection_text(selected)}",
        reply_markup=practice_keyboard(base_dir, selected),
    )


async def on_preview(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("Preparing preview...")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    files = audio_files(base_dir)
    try:
        index = int(query.data.removeprefix(PREVIEW_PREFIX))
        name = files[index]
    except (TypeError, ValueError, IndexError):
        await query.answer("That preview is no longer available.", show_alert=True)
        return

    audio_dir = os.path.join(base_dir, "audio")
    preview_dir = os.path.join(audio_dir, ".previews")
    os.makedirs(preview_dir, exist_ok=True)
    preview_path = os.path.join(preview_dir, f"preview-{index}.mp3")

    if not os.path.isfile(preview_path) or os.path.getmtime(preview_path) < os.path.getmtime(os.path.join(audio_dir, name)):
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", os.path.join(audio_dir, name),
            "-t", "15", "-ac", "1", "-ar", "24000",
            "-codec:a", "libmp3lame", "-b:a", "32k", preview_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            await query.answer("Preview could not be created.", show_alert=True)
            return

    with open(preview_path, "rb") as preview:
        await query.message.reply_audio(
            audio=preview,
            title=f"Preview: {os.path.splitext(name)[0]}",
            filename=f"preview-{os.path.splitext(name)[0]}-.mp3",
        )


async def on_remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    selected = context.user_data.setdefault("selected_audio", [])
    try:
        index = int(query.data.removeprefix(REMOVE_PREFIX))
        removed = selected.pop(index)
    except (TypeError, ValueError, IndexError):
        await query.answer("That track is no longer in the sequence.", show_alert=True)
        return

    await query.message.edit_text(
        f"Removed: {os.path.splitext(removed)[0]}\n\n{selection_text(selected)}",
        reply_markup=practice_keyboard(base_dir, selected),
    )


async def on_undo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    base_dir = os.path.dirname(os.path.abspath(__file__))
    selected = context.user_data.setdefault("selected_audio", [])

    if not selected:
        await query.answer("Nothing to undo", show_alert=True)
        return

    removed = selected.pop()
    await query.answer(f"Removed {os.path.splitext(removed)[0]}")
    await query.message.edit_text(
        f"Undid: {os.path.splitext(removed)[0]}\n\n{selection_text(selected)}",
        reply_markup=practice_keyboard(base_dir, selected),
    )


async def on_fade_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    fade_seconds = int(query.data.removeprefix(FADE_PREFIX))
    context.user_data["fade_seconds"] = fade_seconds
    await query.answer("Fade set" if fade_seconds else "Fade removed")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    selected = context.user_data.setdefault("selected_audio", [])
    await query.message.edit_text(
        f"Track overlap: {'None' if fade_seconds == 0 else f'{fade_seconds // 60} min' if fade_seconds >= 60 else f'{fade_seconds} sec'}\n\n{selection_text(selected)}",
        reply_markup=practice_keyboard(base_dir, selected),
    )


async def on_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("Selection reset")
    context.user_data["selected_audio"] = []
    context.user_data["fade_seconds"] = 0

    base_dir = os.path.dirname(os.path.abspath(__file__))
    await query.message.edit_text(
        "Selection cleared.\n\nNo tracks selected.",
        reply_markup=practice_keyboard(base_dir, []),
    )


_duration_cache: dict[tuple, float] = {}
MIX_BITRATE = "96k"  # mono; soft whispers and crickets stay clean


async def audio_duration(path: str) -> float:
    """Length of an audio file, remembered until the file changes."""
    stat = os.stat(path)
    key = (path, stat.st_mtime, stat.st_size)
    if key not in _duration_cache:
        _duration_cache[key] = await probe_duration(path)
    return _duration_cache[key]


# Backgrounds are matched by loudness, so a volume of 100% sounds the same for
# every file: clearly under the voice (voice tracks sit near -24 LUFS).
BACKGROUND_LUFS = -36.0
LOUDNESS_FILE = os.path.join(DATA_DIR, "loudness.json")
_loudness_cache: dict[str, float] | None = None


async def audio_loudness(path: str) -> float:
    """Integrated loudness (LUFS) of a file, measured once and kept in data/loudness.json."""
    global _loudness_cache
    if _loudness_cache is None:
        try:
            with open(LOUDNESS_FILE, encoding="utf-8") as file:
                _loudness_cache = json.load(file)
        except (OSError, ValueError):
            _loudness_cache = {}
    stat = os.stat(path)
    key = f"{os.path.relpath(path, BASE_DIR)}|{stat.st_mtime:.0f}|{stat.st_size}"
    if key not in _loudness_cache:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=framelog=quiet",
            "-f", "null", "-", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        found = re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", stderr.decode(errors="replace"), re.M)
        if process.returncode != 0 or not found:
            raise RuntimeError(f"Could not measure loudness of {path}")
        _loudness_cache[key] = float(found[-1])
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(LOUDNESS_FILE + ".tmp", "w", encoding="utf-8") as file:
            json.dump(_loudness_cache, file, ensure_ascii=False, indent=0)
        os.replace(LOUDNESS_FILE + ".tmp", LOUDNESS_FILE)
    return _loudness_cache[key]


async def measure_all_loudness() -> None:
    """Measure every track at start-up, so the first mix with a new background is not slowed."""
    audio_dir = os.path.join(BASE_DIR, "audio")
    for root, dirs, files in os.walk(audio_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in sorted(files):
            if name.lower().endswith(".mp3"):
                try:
                    await audio_loudness(os.path.join(root, name))
                except Exception as error:
                    log.warning("Loudness check failed for %s: %s", name, error)


async def probe_duration(path: str) -> float:
    process = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(stderr.decode().strip() or "Could not read audio duration")
    return float(stdout.decode().strip())


async def create_practice_audio(base_dir: str, selected_names: list[str], fade_seconds: int = 0) -> str:
    audio_dir = os.path.join(base_dir, "audio")
    cache_dir = os.path.join(audio_dir, ".cache")
    os.makedirs(cache_dir, exist_ok=True)

    if not selected_names:
        raise ValueError("No audio tracks selected")

    total_duration = 0.0
    source_paths = []
    cache_parts = [f"fade={fade_seconds}"]
    for name in selected_names:
        source_path = os.path.join(audio_dir, name)
        if not os.path.isfile(source_path):
            raise FileNotFoundError(f"Missing audio file: {name}")
        total_duration += await audio_duration(source_path)
        source_paths.append(source_path)
        cache_parts.append(f"{name}:{os.path.getmtime(source_path):.6f}:{os.path.getsize(source_path)}")

    cache_key = hashlib.sha256("\n".join(cache_parts).encode()).hexdigest()[:16]
    output_path = os.path.join(cache_dir, f"mix-{cache_key}.mp3")

    if len(selected_names) > MAX_TRACKS:
        raise ValueError(f"Maximum of {MAX_TRACKS} tracks allowed")
    if total_duration / 60.0 > MAX_ESTIMATED_MINUTES:
        raise ValueError(f"Maximum mix duration is {MAX_ESTIMATED_MINUTES} minutes")

    if os.path.isfile(output_path):
        return output_path

    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    filter_parts = []

    for index, name in enumerate(selected_names):
        source_path = os.path.join(audio_dir, name)
        if not os.path.isfile(source_path):
            raise FileNotFoundError(f"Missing audio file: {name}")
        command.extend(["-i", source_path])
        filter_parts.append(f"[{index}:a]")

    if fade_seconds > 0:
        durations = [await audio_duration(path) for path in source_paths]
        filters = []
        for index in range(len(selected_names)):
            filters.append(f"[{index}:a]asetpts=PTS-STARTPTS[a{index}]")

        if len(selected_names) == 1:
            filters.append("[a0]anull[out]")
        else:
            overlap = float(fade_seconds)
            current_label = "a0"
            for index in range(1, len(selected_names)):
                overlap_for_pair = min(overlap, durations[index - 1], durations[index])
                next_label = f"a{index}"
                output_label = "out" if index == len(selected_names) - 1 else f"mix{index}"
                filters.append(
                    f"[{current_label}][{next_label}]"
                    f"acrossfade=d={overlap_for_pair:.6f}:c1=tri:c2=tri[{output_label}]"
                )
                current_label = output_label
        filter_complex = ";".join(filters)
    else:
        concat_inputs = "".join(filter_parts)
        filter_complex = f"{concat_inputs}concat=n={len(selected_names)}:v=0:a=1[out]"
    command.extend([
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-ac", "1", "-ar", "48000", "-codec:a", "libmp3lame", "-b:a", "32k",
        output_path,
    ])

    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(stderr.decode().strip() or "Could not create practice audio")

    return output_path


async def on_create(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    progress_message = await query.message.reply_text("Preparing your practice audio...\n1/3 Combining tracks")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    selected_names = context.user_data.get("selected_audio", [])

    if not selected_names:
        await query.message.reply_text("Select at least one audio track before pressing Create.")
        return

    try:
        fade_seconds = context.user_data.get("fade_seconds", 0)
        audio_path = await create_practice_audio(base_dir, selected_names, fade_seconds)
        await progress_message.edit_text("Preparing your practice audio...\n2/3 Checking the finished file")
        if os.path.getsize(audio_path) > 49 * 1024 * 1024:
            await query.message.reply_text("The selected tracks are too large for Telegram. Please select fewer tracks.")
            return

        await progress_message.edit_text("Preparing your practice audio...\n3/3 Sending to Telegram")
        for attempt in range(2):
            try:
                with open(audio_path, "rb") as audio_file:
                    await query.message.reply_audio(
                        audio=audio_file,
                        title="Custom Astral Practice",
                        filename="custom-practice.mp3",
                    )
                return
            except TimedOut:
                if attempt == 0:
                    log.warning("Telegram timed out sending practice audio; retrying once")
                    continue
                raise
    except Exception as error:
        log.error("Could not send practice audio", exc_info=error)
        await query.message.reply_text("The audio could not be created or sent. Please try again; Telegram may be temporarily unavailable.")


async def read_background(audio_dir: str, requested: dict | None, span: float) -> dict | None:
    """A background layer request ({name, volume, loop}) checked and sized to `span` seconds."""
    requested = requested or {}
    if not requested.get("name"):
        return None
    name = str(requested["name"])
    path = audio_path(audio_dir, name)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Missing background track: {name}")
    loop = bool(requested.get("loop", True))
    length = span if loop else min(await audio_duration(path), span)
    # 100% brings any file to BACKGROUND_LUFS; the slider scales from there.
    match = 10 ** ((BACKGROUND_LUFS - await audio_loudness(path)) / 20)
    return {
        "name": name,
        "path": path,
        "volume": max(0.0, min(float(requested.get("volume", 100)), 200)) / 100 * match,
        "loop": loop,
        "length": length,
        "cut": length >= span - 0.01,  # still playing when its span ends
    }


def background_filter(input_index: int, layer: dict, label: str, delay: float = 0.0,
                      fade_in: float = 0.0, fade_out: float = 3.0) -> str:
    fades = ""
    if fade_in > 0:
        fades += f",afade=t=in:d={min(fade_in, layer['length'] / 2):.3f}"
    if fade_out > 0:
        fade_out = min(fade_out, layer["length"] / 2)
        fades += f",afade=t=out:st={layer['length'] - fade_out:.3f}:d={fade_out:.3f}:curve=qsin"
    delay_filter = f",adelay={int(delay * 1000)}:all=1" if delay > 0 else ""
    return (
        f"[{input_index}:a]aformat=channel_layouts=mono,aresample=48000,"
        f"atrim=duration={layer['length']:.3f},asetpts=PTS-STARTPTS,"
        f"volume={layer['volume']:.3f}{fades}{delay_filter}[{label}]"
    )


async def create_mini_app_mix(base_dir: str, payload: dict, on_progress=None) -> str:
    """Build the mix; on_progress(fraction) is awaited now and then while ffmpeg runs."""
    tracks = payload.get("tracks", [])
    fade_seconds = max(0, min(float(payload.get("fadeSeconds", 0)), 120))
    if not tracks:
        raise ValueError("No tracks selected")
    if len(tracks) > MAX_TRACKS:
        raise ValueError(f"Maximum of {MAX_TRACKS} tracks allowed")

    audio_dir = os.path.join(base_dir, "audio")
    cache_dir = os.path.join(audio_dir, ".cache")
    os.makedirs(cache_dir, exist_ok=True)

    normalized = []
    total_duration = 0.0
    source_paths = []

    for track in tracks:
        name = str(track.get("name", ""))
        source_path = audio_path(audio_dir, name)
        if not os.path.isfile(source_path):
            raise FileNotFoundError(f"Missing track: {name}")

        source_duration = await audio_duration(source_path)
        start = max(0.0, float(track.get("start", 0)))
        end = min(source_duration, float(track.get("end", source_duration)))
        end = max(start, end)
        duration = end - start
        volume = max(0.0, min(float(track.get("volume", 100)), 200)) / 100

        if duration <= 0:
            raise ValueError(f"Invalid trim range: {name}")

        total_duration += duration
        if total_duration / 60.0 > MAX_ESTIMATED_MINUTES:
            raise ValueError(f"Maximum mix duration is {MAX_ESTIMATED_MINUTES} minutes")

        normalized.append({"name": name, "start": start, "duration": duration, "volume": volume})
        source_paths.append(source_path)

    # The last track fades gently to silence so a sleeping listener is not
    # woken by an abrupt stop: up to END_FADE_SECONDS, at most half the track.
    end_fade = min(END_FADE_SECONDS, normalized[-1]["duration"] / 2)

    # Where each track starts in the mix, once crossfade overlaps are taken out.
    offsets = [0.0]
    for index in range(1, len(normalized)):
        overlap = min(fade_seconds, normalized[index - 1]["duration"], normalized[index]["duration"]) if fade_seconds > 0 else 0.0
        offsets.append(offsets[-1] + normalized[index - 1]["duration"] - overlap)
    sequence_duration = offsets[-1] + normalized[-1]["duration"]

    # Optional background layer under the whole sequence (for example crickets).
    background = await read_background(audio_dir, payload.get("background"), sequence_duration)

    # Optional background for each portion, playing only under that track
    # (for example a prayer under Ham-Sah, crickets under the exits).
    portion_backgrounds = []
    for index, track in enumerate(tracks):
        layer = await read_background(audio_dir, track.get("bg"), normalized[index]["duration"])
        if layer:
            layer["track"] = index
            layer["delay"] = offsets[index]
            portion_backgrounds.append(layer)
    layers = ([background] if background else []) + portion_backgrounds

    cache_key = hashlib.sha256(
        json.dumps(normalized, sort_keys=True).encode()
        + f"|fade={fade_seconds}|end_fade={end_fade:.3f}|br={MIX_BITRATE}".encode()
        + json.dumps([{k: v for k, v in layer.items() if k != "path"} for layer in layers], sort_keys=True).encode()
        + (b"|global-bg" if background else b"")
        # A regenerated source file (same name, new audio) must not reuse an old mix.
        + "".join(
            f"|{os.path.getmtime(path):.6f}:{os.path.getsize(path)}"
            for path in source_paths + [layer["path"] for layer in layers]
        ).encode()
    ).hexdigest()[:16]
    output_path = os.path.join(cache_dir, f"mix-{cache_key}.mp3")
    if os.path.isfile(output_path):
        return output_path

    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for source_path in source_paths:
        command.extend(["-i", source_path])

    filters = []
    last_index = len(normalized) - 1
    for index, track in enumerate(normalized):
        fade_out = ""
        if index == last_index and end_fade > 0:
            fade_out = f",afade=t=out:st={track['duration'] - end_fade:.3f}:d={end_fade:.3f}:curve=qsin"
        filters.append(
            f"[{index}:a]atrim=start={track['start']:.3f}:duration={track['duration']:.3f},"
            f"asetpts=PTS-STARTPTS,volume={track['volume']:.3f}{fade_out}[a{index}]"
        )

    if fade_seconds <= 0:
        concat_inputs = "".join(f"[a{index}]" for index in range(len(normalized)))
        filters.append(f"{concat_inputs}concat=n={len(normalized)}:v=0:a=1[main]")
    elif len(normalized) == 1:
        filters.append("[a0]anull[main]")
    else:
        current_label = "a0"
        for index in range(1, len(normalized)):
            overlap = min(fade_seconds, normalized[index - 1]["duration"], normalized[index]["duration"])
            next_label = f"a{index}"
            output_label = "main" if index == len(normalized) - 1 else f"mix{index}"
            filters.append(f"[{current_label}][{next_label}]acrossfade=d={overlap:.3f}:c1=tri:c2=tri[{output_label}]")
            current_label = output_label

    if layers:
        labels = []
        for number, layer in enumerate(layers):
            if layer["loop"]:
                command.extend(["-stream_loop", "-1"])
            command.extend(["-i", layer["path"]])
            input_index = len(normalized) + number
            label = f"bg{number}"
            if "track" not in layer:
                # Whole-mix layer: fade out with the mix only when it is cut off at the end.
                fade_out = min(END_FADE_SECONDS, layer["length"] / 2) if layer["cut"] else 0.0
                filters.append(background_filter(input_index, layer, label, fade_out=fade_out))
            else:
                last = layer["track"] == last_index
                fade_out = 3.0 if not layer["cut"] else end_fade if last else 5.0
                filters.append(background_filter(input_index, layer, label, delay=layer["delay"],
                                                 fade_in=3.0, fade_out=fade_out))
            labels.append(f"[{label}]")
        filters.append("[main]aformat=channel_layouts=mono,aresample=48000[fg]")
        filters.append(f"[fg]{''.join(labels)}amix=inputs={len(labels) + 1}:duration=first:normalize=0[out]")
    else:
        filters.append("[main]anull[out]")

    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[out]", "-ac", "1", "-ar", "48000",
        "-codec:a", "libmp3lame", "-b:a", MIX_BITRATE,
        "-progress", "pipe:1", "-nostats", output_path + ".part.mp3",
    ])

    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stderr_task = asyncio.create_task(process.stderr.read())
    # ffmpeg reports "out_time_us=..." lines on stdout as it encodes.
    async for line in process.stdout:
        if on_progress and line.startswith(b"out_time_us=") and sequence_duration > 0:
            try:
                done = int(line.split(b"=", 1)[1]) / 1_000_000
            except ValueError:
                continue
            await on_progress(min(1.0, max(0.0, done / sequence_duration)))
    await process.wait()
    stderr = await stderr_task
    if process.returncode != 0:
        raise RuntimeError(stderr.decode().strip() or "Could not create Mini App mix")
    # Only a finished file gets the cache name, so a failed build is never reused.
    os.replace(output_path + ".part.mp3", output_path)
    return output_path


# --- Mini App selections -----------------------------------------------------

def overlap_label(seconds: int, lang: str) -> str:
    if seconds <= 0:
        return {"fa": "هیچ", "en": "None"}[lang]
    if seconds >= 60:
        return digits(seconds // 60, lang) + {"fa": " دقیقه", "en": " min"}[lang]
    return digits(seconds, lang) + {"fa": " ثانیه", "en": " sec"}[lang]


def portion_lines(payload: dict, lang: str) -> str:
    lines = []
    for position, track in enumerate(payload.get("tracks", []), start=1):
        line = f"{digits(position, lang)}. {track_title(track.get('name', '?'), lang)}"
        bg = track.get("bg") or {}
        if bg.get("name"):
            line += f"\n     + {track_title(bg['name'], lang)} ({digits(int(float(bg.get('volume', 40))), lang)}%)"
        lines.append(line)
    return "\n".join(lines)


async def on_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    web_app_data = update.effective_message.web_app_data
    if not web_app_data:
        return
    lang = user_lang(context)
    try:
        log.info("Received Mini App data from %s", update.effective_user.id)
        payload = json.loads(web_app_data.data)
        if payload.get("action") != "selections_ready":
            raise ValueError("Invalid Mini App response")

        # The Mini App sends its language and the phone's time zone.
        if payload.get("lang") in ("fa", "en"):
            lang = context.user_data["lang"] = payload["lang"]
        tz_name = str(payload.get("tz") or "")
        if tz_name:
            try:
                ZoneInfo(tz_name)
                if context.user_data.get("tz") != tz_name:
                    context.user_data["tz"] = tz_name
                    schedule_reminders(context.application, update.effective_user.id, context.user_data)
            except Exception:
                pass

        context.user_data["mini_app_selections"] = payload
        tracks = payload.get("tracks", [])
        seconds = sum(max(0.0, float(t.get("end", 0)) - float(t.get("start", 0))) for t in tracks)
        extra = ""
        background = payload.get("background") or {}
        if background.get("name"):
            extra += text("whole_bg", lang, title=track_title(background["name"], lang))
        if int(payload.get("fadeSeconds", 0)):
            extra += text("overlap", lang, value=overlap_label(int(payload["fadeSeconds"]), lang))
        await update.effective_message.reply_text(
            text("selections_ready", lang, count=digits(len(tracks), lang),
                 minutes=digits(round(seconds / 60), lang), lines=portion_lines(payload, lang), extra=extra),
            reply_markup=ready_keyboard(lang),
        )
    except Exception as error:
        log.error("Could not store Mini App selections", exc_info=error)
        await update.effective_message.reply_text(text("bad_selection", lang), reply_markup=main_keyboard(lang))


async def on_create_mini_app_audio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await create_and_send(query.message, context)


async def on_create_audio_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await create_and_send(update.message, context)


# Users whose audio is being built right now (not persisted: a restart clears it).
BUILDING: set[int] = set()


async def on_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = user_lang(context)
    if update.effective_chat.id in BUILDING:
        await update.message.reply_text(text("busy", lang))
        return
    context.user_data.pop("mini_app_selections", None)
    await update.message.reply_text(text("cancelled", lang), reply_markup=main_keyboard(lang))


async def create_and_send(message, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = user_lang(context)
    payload = context.user_data.get("mini_app_selections")
    if not payload:
        await message.reply_text(text("nothing_to_create", lang), reply_markup=main_keyboard(lang))
        return
    user_id = message.chat_id
    if user_id in BUILDING:
        await message.reply_text(text("busy", lang))
        return
    BUILDING.add(user_id)
    try:
        await build_and_send(message, context, lang, payload)
    finally:
        BUILDING.discard(user_id)


async def build_and_send(message, context: ContextTypes.DEFAULT_TYPE, lang: str, payload: dict) -> None:
    # No keyboard on this message: Telegram refuses to edit a message that
    # carries a reply keyboard, and the progress text is edited as it goes.
    # The Make / Cancel buttons stay on screen; the finished audio brings the main menu.
    progress = await message.reply_text(text("building", lang, percent=digits(0, lang)))
    shown = {"percent": 0, "at": 0.0}

    async def on_progress(fraction: float) -> None:
        # Edit the message at most every 3 seconds, in steps of 5%.
        percent = int(fraction * 100) // 5 * 5
        now = asyncio.get_running_loop().time()
        if percent > shown["percent"] and now - shown["at"] >= 3:
            shown.update(percent=percent, at=now)
            try:
                await progress.edit_text(text("building", lang, percent=digits(percent, lang)))
            except Exception:
                pass

    base_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        path = await create_mini_app_mix(base_dir, payload, on_progress)
        try:
            await progress.edit_text(text("sending", lang))
        except Exception:
            pass  # only a status line; never fail the build over it
        today = datetime.now(user_tz(context)).date()
        title = text("audio_title", lang, date=date_label(today, lang))
        caption = f"🌙 {title}\n\n{portion_lines(payload, lang)}"[:1024]
        with open(path, "rb") as audio_file, open(COVER_THUMB_PATH, "rb") as thumb:
            sent = await message.reply_audio(
                audio=audio_file,
                title=title,
                performer=text("performer", lang),
                caption=caption,
                thumbnail=thumb,
                filename=f"astral-practice-{today.isoformat()}.mp3",
                reply_markup=main_keyboard(lang),
            )
        try:
            await progress.delete()
        except Exception:
            pass
        # Keep the sent file's id: "My last practice" and the night reminder
        # resend it instantly, without building it again.
        context.user_data["last_audio"] = {"file_id": sent.audio.file_id, "caption": caption}
        context.user_data.pop("mini_app_selections", None)
        counts = context.bot_data.setdefault("track_counts", {})
        for track in payload.get("tracks", []):
            counts[track.get("name", "?")] = counts.get(track.get("name", "?"), 0) + 1
        context.bot_data["mixes_created"] = context.bot_data.get("mixes_created", 0) + 1
    except Exception as error:
        log.error("Could not create Mini App mix", exc_info=error)
        # Keep the practice, so Make / Cancel can be pressed again.
        await message.reply_text(text("build_failed", lang), reply_markup=ready_keyboard(lang))


async def send_full_meditation(bot, chat_id: int, bot_data: dict, lang: str, caption: str) -> None:
    """Send the app's Full Astral Meditation: the default for anyone who has not
    created their own practice. Uploaded once, then resent by Telegram's file id
    (a new upload happens only when the file is rebuilt)."""
    version = f"{os.path.getmtime(FULL_MEDITATION_PATH):.0f}"
    cached = bot_data.get("full_meditation") or {}
    if cached.get("version") == version:
        await bot.send_audio(chat_id, cached["file_id"], caption=caption, reply_markup=main_keyboard(lang))
        return
    with open(FULL_MEDITATION_PATH, "rb") as audio, open(COVER_THUMB_PATH, "rb") as thumb:
        sent = await bot.send_audio(
            chat_id, audio, caption=caption, title=text("full_title", lang), performer=text("performer", lang),
            thumbnail=thumb, filename="full-astral-meditation.mp3", reply_markup=main_keyboard(lang),
        )
    bot_data["full_meditation"] = {"version": version, "file_id": sent.audio.file_id}


async def on_full_practice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """The ready-made practice, for anyone who would rather not build their own."""
    lang = user_lang(context)
    await send_full_meditation(context.bot, update.effective_chat.id, context.bot_data, lang,
                               text("full_caption", lang))


async def on_last_practice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = user_lang(context)
    last = context.user_data.get("last_audio")
    if not last:
        # Nothing created yet: the app's full meditation is their practice.
        await send_full_meditation(context.bot, update.effective_chat.id, context.bot_data, lang,
                                   text("full_default", lang))
        return
    await update.message.reply_audio(last["file_id"], caption=last.get("caption"), reply_markup=main_keyboard(lang))


# --- Reminders ---------------------------------------------------------------

NIGHT_TIMES = ["21:30", "22:00", "22:30", "23:00", "23:30"]
MORNING_TIMES = ["05:30", "06:00", "06:30", "07:00", "07:30"]


def parse_hhmm(value: str, tz: ZoneInfo) -> dtime:
    hours, minutes = (int(part) for part in value.split(":"))
    return dtime(hours, minutes, tzinfo=tz)


def schedule_reminders(app: Application, user_id: int, data: dict) -> None:
    """(Re)create this user's night, morning and weekly jobs from their settings."""
    if app.job_queue is None:
        return
    for kind in ("night", "morning", "weekly"):
        for job in app.job_queue.get_jobs_by_name(f"{kind}-{user_id}"):
            job.schedule_removal()
    tz = user_tz(data)
    night, morning = data.get("night"), data.get("morning")
    if night:
        app.job_queue.run_daily(night_job, parse_hhmm(night, tz), chat_id=user_id, user_id=user_id,
                                name=f"night-{user_id}")
    if morning:
        app.job_queue.run_daily(morning_job, parse_hhmm(morning, tz), chat_id=user_id, user_id=user_id,
                                name=f"morning-{user_id}")
        # Weekly summary on Fridays (0 = Sunday), 15 minutes after the morning review.
        hours, minutes = (int(part) for part in morning.split(":"))
        later = (hours * 60 + minutes + 15) % (24 * 60)
        app.job_queue.run_daily(weekly_job, dtime(later // 60, later % 60, tzinfo=tz), days=(5,),
                                chat_id=user_id, user_id=user_id, name=f"weekly-{user_id}")


def reminder_menu(data: dict) -> tuple[str, InlineKeyboardMarkup]:
    lang = data.get("lang", DEFAULT_LANG)
    off = text("off", lang)
    body = text("remind_menu", lang,
                night=digits(data.get("night") or off, lang),
                morning=digits(data.get("morning") or off, lang),
                tz=data.get("tz") or DEFAULT_TZ)

    def row(kind: str, times: list[str]) -> list[list[InlineKeyboardButton]]:
        current = data.get(kind)
        buttons = [InlineKeyboardButton(("✓ " if current == value else "") + digits(value, lang),
                                        callback_data=f"rem:{kind}:{value}") for value in times]
        buttons.append(InlineKeyboardButton(("✓ " if not current else "") + text("off_button", lang),
                                            callback_data=f"rem:{kind}:off"))
        return [buttons[:3], buttons[3:]]

    keyboard = (
        [[InlineKeyboardButton(text("night_header", lang), callback_data="noop")]]
        + row("night", NIGHT_TIMES)
        + [[InlineKeyboardButton(text("morning_header", lang), callback_data="noop")]]
        + row("morning", MORNING_TIMES)
    )
    return body, InlineKeyboardMarkup(keyboard)


async def on_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    body, keyboard = reminder_menu(context.user_data)
    await update.message.reply_text(body, reply_markup=keyboard)


async def on_reminder_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    _, kind, value = query.data.split(":", 2)
    if kind not in ("night", "morning"):
        await query.answer()
        return
    allowed = NIGHT_TIMES if kind == "night" else MORNING_TIMES
    context.user_data[kind] = value if value in allowed else None
    schedule_reminders(context.application, update.effective_user.id, context.user_data)
    await query.answer("✓")
    body, keyboard = reminder_menu(context.user_data)
    try:
        await query.edit_message_text(body, reply_markup=keyboard)
    except Exception:
        pass


async def on_noop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()


async def night_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    data = context.application.user_data.get(context.job.user_id, {})
    lang = data.get("lang", DEFAULT_LANG)
    last = data.get("last_audio")
    try:
        if last:
            await context.bot.send_audio(context.job.chat_id, last["file_id"], caption=text("night_message", lang),
                                         reply_markup=main_keyboard(lang))
        else:
            # Nothing created yet: send the app's full meditation instead.
            await send_full_meditation(context.bot, context.job.chat_id, context.bot_data, lang,
                                       text("night_message", lang) + "\n\n" + text("full_default", lang))
    except Forbidden:
        log.info("User %s blocked the bot; night reminder skipped", context.job.user_id)


def journal_keyboard(lang: str, day: str) -> InlineKeyboardMarkup:
    labels = [InlineKeyboardButton(text(f"dream_{key}", lang), callback_data=f"dream:{key}:{day}")
              for key in DREAM_KEYS]
    return InlineKeyboardMarkup([labels[:2], labels[2:]])


async def morning_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = context.job.user_id
    data = context.application.user_data.get(user_id, {})
    lang = data.get("lang", DEFAULT_LANG)
    today = datetime.now(user_tz(data)).date().isoformat()
    try:
        morning_id = context.bot_data.get("morning_file_id")
        if morning_id:
            await context.bot.send_audio(context.job.chat_id, morning_id, caption=text("morning_message", lang),
                                         reply_markup=main_keyboard(lang))
        else:
            with open(MORNING_PATH, "rb") as audio:
                sent = await context.bot.send_audio(context.job.chat_id, audio, caption=text("morning_message", lang),
                                                    title=text("performer", lang), performer="☀️",
                                                    reply_markup=main_keyboard(lang))
            context.bot_data["morning_file_id"] = sent.audio.file_id
        await context.bot.send_message(context.job.chat_id, text("journal_question", lang),
                                       reply_markup=journal_keyboard(lang, today))
    except Forbidden:
        log.info("User %s blocked the bot; morning reminder skipped", user_id)


# --- Dream journal -----------------------------------------------------------

def journal_overview(data: dict, lang: str) -> tuple[str, str]:
    journal = data.get("journal", {})
    today = datetime.now(user_tz(data)).date()
    week = " ".join(DREAM_EMOJI.get(journal.get((today - timedelta(days=n)).isoformat()), "·")
                    for n in range(6, -1, -1))
    recent = [journal[day] for day in journal if (today - date.fromisoformat(day)).days < 30]
    if not recent:
        return week, text("no_entries", lang)
    month = "\n".join(f"{text(f'dream_{key}', lang)}: {digits(recent.count(key), lang)}" for key in DREAM_KEYS)
    return week, month


async def on_journal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = user_lang(context)
    week, month = journal_overview(context.user_data, lang)
    today = datetime.now(user_tz(context)).date().isoformat()
    await update.message.reply_text(text("journal_summary", lang, week=week, month=month),
                                    reply_markup=journal_keyboard(lang, today))


async def on_dream_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    lang = user_lang(context)
    try:
        _, key, day = query.data.split(":", 2)
        date.fromisoformat(day)
    except ValueError:
        await query.answer()
        return
    if key not in DREAM_KEYS:
        await query.answer()
        return
    context.user_data.setdefault("journal", {})[day] = key
    await query.answer("✓")
    try:
        await query.edit_message_text(
            text("dream_saved", lang, result=text(f"dream_{key}", lang)) + "\n\n" + text(f"encourage_{key}", lang)
        )
    except Exception:
        pass


async def weekly_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    data = context.application.user_data.get(context.job.user_id, {})
    lang = data.get("lang", DEFAULT_LANG)
    if not data.get("journal"):
        return
    week, month = journal_overview(data, lang)
    try:
        await context.bot.send_message(context.job.chat_id, text("weekly_summary", lang, week=week, month=month),
                                       reply_markup=main_keyboard(lang))
    except Forbidden:
        pass


# --- Teacher's overview ------------------------------------------------------

async def on_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/stats, only for ADMIN_IDS: what students use and what they remember."""
    if update.effective_user.id not in ADMIN_IDS:
        return
    users = context.application.user_data
    week_ago = date.today() - timedelta(days=7)
    results = {key: 0 for key in DREAM_KEYS}
    for data in users.values():
        for day, key in data.get("journal", {}).items():
            if date.fromisoformat(day) >= week_ago and key in results:
                results[key] += 1
    top = sorted(context.bot_data.get("track_counts", {}).items(), key=lambda item: -item[1])[:8]
    lines = [
        "📊 Astral Practice",
        f"Users: {len(users)}",
        f"Night reminders on: {sum(1 for d in users.values() if d.get('night'))}",
        f"Morning reminders on: {sum(1 for d in users.values() if d.get('morning'))}",
        f"Mixes created: {context.bot_data.get('mixes_created', 0)}",
        "",
        "Dream journal, last 7 days:",
        *(f"  {DREAM_EMOJI[key]} {key}: {count}" for key, count in results.items()),
        "",
        "Most used tracks:",
        *(f"  {count}× {track_title(name, 'en')}" for name, count in top),
    ]
    await update.message.reply_text("\n".join(lines), reply_markup=main_keyboard(user_lang(context)))


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is missing: put it in astral_practice/.env")
    request = HTTPXRequest(
        connect_timeout=30.0,
        read_timeout=600.0,
        write_timeout=600.0,
        media_write_timeout=600.0,
    )
    os.makedirs(DATA_DIR, exist_ok=True)
    # Each student's choices, last audio, reminders and journal survive restarts.
    persistence = PicklePersistence(filepath=os.path.join(DATA_DIR, "bot_state.pickle"))
    app = (Application.builder().token(token).request(request)
           .persistence(persistence).post_init(post_init).build())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", on_stats))
    app.add_handler(CommandHandler("menu", on_menu))
    app.add_handler(CallbackQueryHandler(on_create, pattern=f"^{CREATE}$"))
    app.add_handler(CallbackQueryHandler(on_create_mini_app_audio, pattern="^create_mini_app_audio$"))
    app.add_handler(CallbackQueryHandler(on_reminder_choice, pattern="^rem:"))
    app.add_handler(CallbackQueryHandler(on_dream_answer, pattern="^dream:"))
    app.add_handler(CallbackQueryHandler(on_noop, pattern="^noop$"))
    app.add_handler(CallbackQueryHandler(on_reset, pattern=f"^{RESET}$"))
    app.add_handler(CallbackQueryHandler(on_undo, pattern=f"^{UNDO}$"))
    app.add_handler(CallbackQueryHandler(on_remove, pattern=f"^{REMOVE_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_preview, pattern=f"^{PREVIEW_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_fade_selected, pattern=f"^{FADE_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_audio_selected, pattern=f"^{AUDIO_PREFIX}"))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, on_web_app_data))
    app.add_handler(MessageHandler(button_filter("full"), on_full_practice))
    app.add_handler(MessageHandler(button_filter("create"), on_create_audio_button))
    app.add_handler(MessageHandler(button_filter("cancel"), on_cancel))
    app.add_handler(MessageHandler(button_filter("last"), on_last_practice))
    app.add_handler(MessageHandler(button_filter("remind"), on_reminders))
    app.add_handler(MessageHandler(button_filter("journal"), on_journal))
    app.add_handler(MessageHandler(button_filter("lang"), on_language))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_any_text))
    app.add_error_handler(on_error)
    log.info("Astral Practice bot is running")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
