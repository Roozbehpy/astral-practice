"""Astral Practice — Telegram bot.

Stage 1: /start shows a single "Create" button.
"""
import asyncio
import hashlib
import re
import json
import logging
import os

from dotenv import load_dotenv
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    Update,
    WebAppInfo,
)
from telegram.error import TimedOut
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters
from telegram.request import HTTPXRequest

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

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


def audio_path(audio_dir: str, name: str) -> str:
    """Path of a track named relative to audio/ (e.g. "Prayers/x.mp3"); never outside it."""
    root = os.path.realpath(audio_dir)
    path = os.path.realpath(os.path.join(root, str(name)))
    hidden = any(part.startswith(".") for part in os.path.relpath(path, root).split(os.sep))
    if os.path.commonpath([root, path]) != root or hidden:
        raise FileNotFoundError(f"Missing track: {name}")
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


OPEN_CREATOR_TEXT = "🧩 Open Practice Creator"
CREATE_AUDIO_TEXT = "🎵 Create Audio"


def main_keyboard():
    """The keyboard that always stays at the bottom of the chat, so nobody has to type."""
    mini_app_url = os.environ.get("MINI_APP_URL", "").strip()
    if not mini_app_url.startswith("https://"):
        return InlineKeyboardMarkup([[
            InlineKeyboardButton("Practice Creator unavailable", callback_data="creator_unavailable")
        ]])
    # Must be a reply-keyboard button: Telegram.WebApp.sendData() only works
    # for Mini Apps launched from a KeyboardButton, not an inline button.
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton(OPEN_CREATOR_TEXT, web_app=WebAppInfo(url=mini_app_url))],
            [KeyboardButton(CREATE_AUDIO_TEXT)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["selected_audio"] = []
    context.user_data["fade_seconds"] = 0
    await update.message.reply_text(
        "Create your own astral practice.\n\n"
        f"1. Tap \"{OPEN_CREATOR_TEXT}\" below and build your mix.\n"
        f"2. Press Done, then tap \"{CREATE_AUDIO_TEXT}\".",
        reply_markup=main_keyboard(),
    )


async def on_any_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Any other message just brings the buttons back."""
    await update.message.reply_text(
        f"Use the buttons below: \"{OPEN_CREATOR_TEXT}\" to build a mix, \"{CREATE_AUDIO_TEXT}\" to make it.",
        reply_markup=main_keyboard(),
    )


async def post_init(app: Application) -> None:
    # Shown before a new user presses Start, and in the bot's profile.
    await app.bot.set_my_description(
        "Build your own astral practice audio: relaxation, Ham-Sah, prayers, mantras and nature sounds.\n\n"
        "Tap Start below. Everything else is done with buttons, no typing needed."
    )
    await app.bot.set_my_short_description("Build your own astral practice audio with buttons, no typing.")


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


async def audio_duration(path: str) -> float:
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
    return {
        "name": name,
        "path": path,
        "volume": max(0.0, min(float(requested.get("volume", 40)), 200)) / 100,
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


async def create_mini_app_mix(base_dir: str, payload: dict) -> str:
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
        + f"|fade={fade_seconds}|end_fade={end_fade:.3f}".encode()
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
        "-codec:a", "libmp3lame", "-b:a", "32k", output_path,
    ])

    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(stderr.decode().strip() or "Could not create Mini App mix")

    return output_path


async def on_web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    web_app_data = update.effective_message.web_app_data
    if not web_app_data:
        return

    try:
        log.info("Received Mini App Web App data: %s", web_app_data.data)
        payload = json.loads(web_app_data.data)
        if payload.get("action") != "selections_ready":
            raise ValueError("Invalid Mini App response")

        context.user_data["mini_app_selections"] = payload
        tracks = payload.get("tracks", [])
        track_count = len(tracks)
        def title(name) -> str:
            return os.path.splitext(os.path.basename(str(name)))[0]

        selection_lines = "\n".join(
            f"{position}. {title(track.get('name', 'Unknown'))}"
            + (f"\n     + {title(track['bg']['name'])} ({int(float(track['bg'].get('volume', 40)))}%"
               f"{', looped' if track['bg'].get('loop', True) else ''})"
               if (track.get("bg") or {}).get("name") else "")
            for position, track in enumerate(tracks, start=1)
        )
        fade_seconds = int(payload.get("fadeSeconds", 0))
        fade_label = "None" if fade_seconds == 0 else f"{fade_seconds // 60} min" if fade_seconds >= 60 else f"{fade_seconds} sec"
        background = payload.get("background") or {}
        background_line = ""
        if background.get("name"):
            background_title = os.path.splitext(os.path.basename(str(background["name"])))[0]
            background_line = (
                f"\nWhole-mix background: {background_title} ({int(float(background.get('volume', 40)))}%"
                f"{', looped' if background.get('loop', True) else ''})"
            )
        await update.effective_message.reply_text(
            f"Selections ready: {track_count} track{'s' if track_count != 1 else ''}.\n\n{selection_lines}\n\nOverlap: {fade_label}{background_line}\n\nTap \"{CREATE_AUDIO_TEXT}\" to make it.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🎵 Create Audio", callback_data="create_mini_app_audio")
            ]]),
        )
    except Exception as error:
        log.error("Could not store Mini App selections", exc_info=error)
        await update.effective_message.reply_text("The selections could not be read. Please open the Creator again.")


async def on_create_mini_app_audio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await create_and_send(query.message, context)


async def on_create_audio_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await create_and_send(update.message, context)


async def create_and_send(message, context: ContextTypes.DEFAULT_TYPE) -> None:
    payload = context.user_data.get("mini_app_selections")
    if not payload:
        await message.reply_text(
            f"Nothing to create yet. Tap \"{OPEN_CREATOR_TEXT}\", build your mix and press Done first.",
            reply_markup=main_keyboard(),
        )
        return

    progress = await message.reply_text("Creating your practice audio...")
    base_dir = os.path.dirname(os.path.abspath(__file__))

    try:
        audio_path = await create_mini_app_mix(base_dir, payload)
        await progress.edit_text("Sending your practice audio...")
        with open(audio_path, "rb") as audio_file:
            await message.reply_audio(
                audio=audio_file,
                title="Custom Astral Practice",
                filename="custom-practice.mp3",
            )
    except Exception as error:
        log.error("Could not create Mini App mix", exc_info=error)
        await message.reply_text("The Mini App mix could not be created. Please try again.")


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
    app = Application.builder().token(token).request(request).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_create, pattern=f"^{CREATE}$"))
    app.add_handler(CallbackQueryHandler(on_create_mini_app_audio, pattern="^create_mini_app_audio$"))
    app.add_handler(CallbackQueryHandler(on_reset, pattern=f"^{RESET}$"))
    app.add_handler(CallbackQueryHandler(on_undo, pattern=f"^{UNDO}$"))
    app.add_handler(CallbackQueryHandler(on_remove, pattern=f"^{REMOVE_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_preview, pattern=f"^{PREVIEW_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_fade_selected, pattern=f"^{FADE_PREFIX}"))
    app.add_handler(CallbackQueryHandler(on_audio_selected, pattern=f"^{AUDIO_PREFIX}"))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, on_web_app_data))
    app.add_handler(MessageHandler(filters.TEXT & filters.Regex(f"^{re.escape(CREATE_AUDIO_TEXT)}$"), on_create_audio_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_any_text))
    app.add_error_handler(on_error)
    log.info("Astral Practice bot is running")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
