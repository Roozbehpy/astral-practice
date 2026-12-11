"""Generate the Farsi sleep-practice recordings with ElevenLabs.

Builds three files in audio/ from the script in scripts/sleep-practice-script.md:
  Sleep 1 - Relaxation and Supplication.mp3
  Sleep 2 - Ham-Sah.mp3
  Morning Retrospection.mp3

Needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env.

Usage:
  .venv/bin/python scripts/make_sleep_audio.py --list-voices   # pick a voice id
  .venv/bin/python scripts/make_sleep_audio.py                 # build all three files
  .venv/bin/python scripts/make_sleep_audio.py --only 2        # rebuild one part (1, 2 or morning)

Spoken phrases are cached in audio/.tts-cache, so re-running only pays for changed text.
"""
import argparse
import array
import hashlib
import json
import os
import subprocess
import sys

import httpx
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
CACHE_DIR = os.path.join(AUDIO_DIR, ".tts-cache")
MANIFEST = os.path.join(BASE_DIR, "docs", "audio-manifest.json")
RATE = 44100
API = "https://api.elevenlabs.io/v1"

load_dotenv(os.path.join(BASE_DIR, ".env"))
API_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
# eleven_v3 supports Persian and understands delivery tags such as [softly], [whispers].
MODEL_ID = os.environ.get("ELEVENLABS_MODEL_ID", "eleven_v3").strip()
DELIVERY = os.environ.get("ELEVENLABS_DELIVERY_TAG", "[softly]").strip()


# --- Script -----------------------------------------------------------------
# ("say", text) speaks a phrase, ("pause", seconds) is silence,
# ("whisper", text) speaks in a whisper, ("sah", volume) is one soft exhaled "Saah".

def say(text): return ("say", text)
def whisper(text): return ("whisper", text)
def pause(seconds): return ("pause", seconds)
def sah(volume=1.0): return ("sah", volume)


PART_1 = [
    pause(2),
    say("شب بخیر."), pause(3),
    say("پیش از شروع، به پشت دراز بکشید. اگر می‌توانید، سرتان رو به شمال باشد."), pause(2),
    say("دست‌ها و پاها را کمی باز کنید، مثل یک ستارهٔ پنج‌پر."), pause(2),
    say("بگذارید تخت تمام وزن بدنتان را نگه دارد."), pause(3),
    say("چشم‌ها را ببندید."), pause(5),
    say("یک نفس آرام بکشید… و رهایش کنید."), pause(5),
    say("امشب با خواب نمی‌جنگیم، و کورکورانه هم در آن فرو نمی‌رویم."), pause(1.5),
    say("سوار بر خواب می‌شویم؛ درون بیدار، در حالی که بدن استراحت می‌کند."), pause(5),
    say("حالا توجهتان را به پاهایتان ببرید."), pause(2),
    say("انگشتان پا را حس کنید… کف پاها… پاشنه‌ها."), pause(2),
    say("بگذارید سنگین شوند… نرم… کاملاً آرام."), pause(10),
    say("مچ پاها… ساق‌ها… زانوها."), pause(2),
    say("بگذارید همهٔ تنش از آن‌ها بیرون برود."), pause(10),
    say("ران‌ها… لگن… بگذارید در تخت فرو بروند."), pause(10),
    say("شکم. بگذارید نرم باشد. نفس خودش، آرام، آن را بالا و پایین می‌برد."), pause(8),
    say("سینه… پشت… تک‌تک عضله‌های کنار ستون فقرات، رها."), pause(10),
    say("دست‌ها… انگشتان… ساعدها… بازوها… شانه‌ها."), pause(2),
    say("بگذارید شانه‌ها پایین بیفتند. سنگین… شل…"), pause(10),
    say("گردن… فک. فک را شل کنید، دندان‌ها کمی از هم فاصله بگیرند."), pause(6),
    say("صورت… گونه‌ها… چشم‌ها، آسوده پشت پلک‌های بسته…"), pause(2),
    say("پیشانی، صاف و گشاده."), pause(8),
    say("حالا تمام بدنتان آرام است، از نوک پا تا بالای سر."), pause(2),
    say("سنگین، گرم و ساکن."), pause(15),
    say("حالا از ته دل، با عشق، همان‌طور که فرزند با مادرش حرف می‌زند،"), pause(1),
    say("رو به مادر الهی‌مان، کندالینی، می‌کنیم."), pause(2),
    say("در دل، همراه من تکرار کنید."), pause(4),
    say("مادر الهی…"), pause(4),
    say("مادرم، با تمام وجودم از تو می‌خواهم…"), pause(5),
    say("امشب مرا آگاهانه از بدنم بیرون ببر."), pause(5),
    say("به من بیاموز، راهنمایی‌ام کن، آنچه را باید بدانم به من نشان بده."), pause(5),
    say("و وقتی بیرون از بدنم هستم… بگذار بدانم که بیرونم."), pause(5),
    say("بگذار وقتی برمی‌گردم، همه‌چیز را به یاد بیاورم."), pause(10),
    say("حالا درخواست را رها کنید. به آن نچسبید. او شنیده است."), pause(15),
]


def ham_sah_part():
    steps = [
        pause(2),
        say("حالا با مانترای هام‌ساه نفس می‌کشیم."), pause(3),
        say("آرام و عمیق از راه بینی نفس را به درون می‌کشیم،"), pause(1),
        say("و در درون، بی‌صدا، می‌گوییم: هاااممم."), pause(2),
        say("هم‌زمان با دم، تصور می‌کنیم که انرژی آفریننده از ستون فقرات بالا می‌رود و به مغز می‌رسد."), pause(3),
        say("بعد کوتاه و سریع از راه دهان، با یک آه نرم، بیرون می‌دهیم:"), pause(0.5), sah(1.0), pause(4),
        say("دم بلند است. بازدم کوتاه است."), pause(1.5),
        say("با من نفس بکشید."), pause(3),
    ]
    # Four guided breaths: a whispered "in… Haaam", ~6 s inhale, then the audible "Saah".
    for cue in ["دم… هاااممم…", "دم… هاااممم…", "دم… آرام، عمیق…", "دم بلند… بازدم کوتاه."]:
        steps += [whisper(cue), pause(4.5), sah(1.0), pause(2)]
    # Six breaths with no words.
    for _ in range(6):
        steps += [pause(6), sah(0.95), pause(2)]
    steps += [
        say("همین‌طور ادامه دهید. فقط هام‌ساه در ذهنتان طنین دارد. هیچ چیز دیگر."), pause(4),
        say("اگر فکری آمد، خاطره‌ای، آرزویی یا نگرانی‌ای، با آن نجنگید."), pause(1.5),
        say("نگاهش کنید. درکش کنید. تحلیلش کنید… و فراموشش کنید."), pause(2),
        say("بعد به نفس برگردید."), pause(4),
    ]
    # About 8 minutes of wordless breaths (8 s each), each "Saah" a little quieter,
    # with one whispered reminder half way through.
    cycles = 60
    for index in range(cycles):
        volume = 0.9 - 0.8 * index / (cycles - 1)  # 0.9 -> 0.1
        steps += [pause(6), sah(volume), pause(2)]
        if index == cycles // 2:
            steps += [pause(2), whisper("خواب‌آلودگی دارد می‌آید. بگذارید بیاید. سوارش شوید… درون بیدار بمانید…"), pause(3)]
    steps += [
        pause(4),
        whisper("حالا خودتان ادامه دهید… و بگذارید خواب شما را ببرد… بیدار."),
        pause(10),
    ]
    return steps


MORNING = [
    pause(5),
    say("صبح بخیر…"), pause(5),
    say("تکان نخورید. همان‌طور که هستید بمانید. چشم‌ها بسته."), pause(8),
    say("پیش از آنکه روز شروع شود… از خودتان بپرسید: همین حالا کجا بودم؟"), pause(10),
    say("چه می‌کردم؟ چه کسی با من بود؟ چه دیدم؟"), pause(15),
    say("آرام به عقب برگردید، بی‌آنکه بدن را تکان دهید."), pause(1.5),
    say("خواب را از آخر به اول دنبال کنید؛ از آخرین لحظه‌ای که یادتان هست… به قبل از آن… و قبل‌تر."), pause(20),
    say("قضاوتش نکنید. هنوز توضیحش ندهید. فقط به یاد بیاورید."), pause(15),
    say("اگر چیزی یادتان نیامد، اشکالی ندارد. کمی بیشتر بی‌حرکت بمانید."), pause(1.5),
    say("اغلب تکهٔ کوچکی برمی‌گردد، و بقیه هم پشت سرش می‌آید."), pause(20),
    say("حالا آرام چشم‌هایتان را باز کنید."), pause(1.5),
    say("هرچه را به یاد دارید بنویسید؛ پیش از آنکه با کسی حرف بزنید و پیش از آنکه به گوشی‌تان نگاه کنید."), pause(5),
    say("تنها خواب‌هایی که از مرکز عاطفی برتر می‌آیند، خواب‌های نمادین و تمثیلی، حامل آموزش‌اند."), pause(1.5),
    say("آن‌ها را نگه دارید و با حوصله معنایشان را مطالعه کنید."), pause(5),
    say("روزی آگاهانه داشته باشید."), pause(3),
]

SAH_TEXT = "[exhales softly] ساه"

PARTS = {
    "1": ("Sleep 1 - Relaxation and Supplication.mp3", "Sleep 1 - Relaxation and Supplication", lambda: PART_1, True),
    "2": ("Sleep 2 - Ham-Sah.mp3", "Sleep 2 - Ham-Sah", ham_sah_part, True),
    "morning": ("Morning Retrospection.mp3", "Morning Retrospection", lambda: MORNING, False),
}


# --- ElevenLabs ---------------------------------------------------------------

def tts_text(text: str, tag: str) -> str:
    if MODEL_ID.startswith("eleven_v3") and tag and not text.startswith("["):
        return f"{tag} {text}"
    return text


def synthesize(client: httpx.Client, text: str) -> str:
    """Return the path of a cached MP3 for this text, calling ElevenLabs if needed."""
    settings = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True}
    key = hashlib.sha256(json.dumps([VOICE_ID, MODEL_ID, text, settings], ensure_ascii=False).encode()).hexdigest()[:20]
    path = os.path.join(CACHE_DIR, f"{key}.mp3")
    if os.path.isfile(path):
        return path
    response = client.post(
        f"{API}/text-to-speech/{VOICE_ID}",
        params={"output_format": "mp3_44100_128"},
        json={"text": text, "model_id": MODEL_ID, "language_code": "fa", "voice_settings": settings},
        timeout=120,
    )
    if response.status_code != 200:
        raise SystemExit(f"ElevenLabs error {response.status_code} for {text!r}: {response.text[:400]}")
    with open(path, "wb") as file:
        file.write(response.content)
    print(f"  generated: {text[:50]}")
    return path


def decode(path: str) -> array.array:
    """Decode an audio file to mono 16-bit samples at RATE."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    samples = array.array("h")
    samples.frombytes(raw)
    return samples


def trim_silence(samples: array.array, threshold: int = 300) -> array.array:
    start, end = 0, len(samples)
    while start < end and abs(samples[start]) < threshold:
        start += 1
    while end > start and abs(samples[end - 1]) < threshold:
        end -= 1
    pad = int(RATE * 0.05)
    return samples[max(0, start - pad):min(len(samples), end + pad)]


def scaled(samples: array.array, volume: float) -> array.array:
    return array.array("h", (int(s * volume) for s in samples))


def build(client: httpx.Client, steps: list, output_path: str) -> float:
    sah_clip = trim_silence(decode(synthesize(client, SAH_TEXT)))
    out = array.array("h")
    for kind, value in steps:
        if kind == "pause":
            out.extend(array.array("h", bytes(2 * int(RATE * value))))
        elif kind == "sah":
            out.extend(scaled(sah_clip, value))
        else:
            tag = "[whispers]" if kind == "whisper" else DELIVERY
            out.extend(trim_silence(decode(synthesize(client, tts_text(value, tag)))))

    raw_path = output_path + ".raw"
    with open(raw_path, "wb") as file:
        file.write(out.tobytes())
    try:
        # Gentle, quiet master: low loudness target, soft high cut, mono 128k.
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", raw_path,
             "-af", "lowpass=f=9000,loudnorm=I=-24:TP=-3:LRA=11",
             "-ar", str(RATE), "-codec:a", "libmp3lame", "-b:a", "128k", output_path],
            check=True,
        )
    finally:
        os.remove(raw_path)
    return len(out) / RATE


def update_manifest(name: str, title: str, duration: float) -> None:
    with open(MANIFEST, encoding="utf-8") as file:
        manifest = json.load(file)
    tracks = [t for t in manifest["tracks"] if t["name"] != name]
    tracks.append({"name": name, "title": title, "duration": round(duration, 3)})
    manifest["tracks"] = sorted(tracks, key=lambda t: t["name"].lower())
    with open(MANIFEST, "w", encoding="utf-8") as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2)
        file.write("\n")


def list_voices(client: httpx.Client) -> None:
    response = client.get(f"{API}/voices", timeout=60)
    response.raise_for_status()
    for voice in response.json().get("voices", []):
        labels = ", ".join(f"{k}: {v}" for k, v in (voice.get("labels") or {}).items())
        print(f"{voice['voice_id']}  {voice['name']}  ({labels})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list-voices", action="store_true")
    parser.add_argument("--only", choices=list(PARTS))
    args = parser.parse_args()

    if not API_KEY:
        sys.exit("ELEVENLABS_API_KEY is missing: add it to .env")
    client = httpx.Client(headers={"xi-api-key": API_KEY})

    if args.list_voices:
        list_voices(client)
        return
    if not VOICE_ID:
        sys.exit("ELEVENLABS_VOICE_ID is missing: run with --list-voices and add one to .env")

    os.makedirs(CACHE_DIR, exist_ok=True)
    for key, (filename, title, steps, in_manifest) in PARTS.items():
        if args.only and args.only != key:
            continue
        print(f"Building {filename} ...")
        output_path = os.path.join(AUDIO_DIR, filename)
        duration = build(client, steps(), output_path)
        if in_manifest:
            update_manifest(filename, title, duration)
        print(f"  saved {output_path} ({duration / 60:.1f} min)")


if __name__ == "__main__":
    main()
