"""Generate the Farsi sleep-practice recordings with ElevenLabs.

Builds these files from the script in scripts/sleep-practice-script.md:
  audio/guide/: Relaxation and Supplication, Ham-Sah(long), Ham-Sah (short), Deepening,
  Astral 4-6 (cut from the full meditation), reminding_before_sleep
  audio/Imagination/: Spiritual Temple, Jungle, Calm Sea
  audio/Background/: Water and Nature
  output/: Full Astral Meditation, Morning Retrospection (not offered for mixing)
Then refreshes the Mini App's track list and previews (scripts/sync_audio.py).

Needs ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env.

Usage:
  .venv/bin/python scripts/make_sleep_audio.py --list-voices   # pick a voice id
  .venv/bin/python scripts/make_sleep_audio.py                 # build all three files
  .venv/bin/python scripts/make_sleep_audio.py --only full     # rebuild one part
                                       # (1, 2, morning, full, temple, jungle, sea, water)
  .venv/bin/python scripts/make_sleep_audio.py --list-prayers  # prayers in audio/Prayers
  .venv/bin/python scripts/make_sleep_audio.py --only full --prayer "asma ol hosna.mp3"
                                       # full meditation with that prayer under Ham-Sah (max 12 min)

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
# Finished, stand-alone versions (not offered for mixing) go here.
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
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
# say/whisper take an optional volume (1.0 = normal) to make later phrases quieter.
# ("mark", name) records the current time, so a background track can start there.

def say(text, volume=1.0): return ("say", text, volume)
def mark(name): return ("mark", name, 1.0)
def whisper(text, volume=1.0): return ("whisper", text, volume)
def pause(seconds): return ("pause", seconds, 1.0)
def sah(volume=1.0): return ("sah", None, volume)


PART_1 = [
    pause(2),
    say("شَب بِخِیر."), pause(3),
    say("پیش اَز شُروع، بِه پُشت دِراز بِکِشید. اَگَر می‌تَوانید، سَرِتان رو بِه شُمال باشَد."), pause(2),
    say("دَست‌ها و پاها را کَمی باز کُنید، مِثلِ یِک سِتارهٔ پَنج‌پَر."), pause(2),
    say("بُگذارید تَخت، تَمامِ وَزنِ بَدَنِتان را نِگَه دارَد."), pause(3),
    say("چَشم‌ها را بِبَندید."), pause(5),
    say("یِک نَفَسِ آرام بِکِشید… و رَهایَش کُنید."), pause(5),
    say("اِمشَب با خواب نِمی‌جَنگیم، و کورکورانه هَم دَر آن فُرو نِمی‌رَویم."), pause(1.5),
    say("سَوار بَر خواب می‌شَویم؛ دَرون بیدار، دَر حالی کِه بَدَن اِستِراحَت می‌کُنَد."), pause(5),
    # Body scan: each part is its own phrase with time to rest on it.
    say("حالا تَوَجُّهِتان را بِه پاهایِتان بِبَرید."), pause(3),
    say("اَنگُشتانِ پا را حِس کُنید…"), pause(3), say("کَفِ پاها…"), pause(3), say("پاشْنه‌ها."), pause(3),
    say("بُگذارید سَنگین شَوَند… نَرم… کامِلاً آرام."), pause(10),
    say("مُچِ پاها…"), pause(3), say("ساق‌ها…"), pause(3), say("زانوها."), pause(3),
    say("بُگذارید هَمهٔ گِرِفتِگی‌ها اَز آن‌ها بیرون بِرَوَد."), pause(10),
    say("ران‌ها…"), pause(3), say("لَگَن…"), pause(3), say("بُگذارید دَر تَخت فُرو بِرَوَند."), pause(10),
    say("شِکَم."), pause(2), say("بُگذارید نَرم باشَد."), pause(1.5),
    say("نَفَس…"), pause(0.5), say("خودَش، آرام، آن را بالا و پایین می‌بَرَد."), pause(8),
    say("سینه…"), pause(3), say("پُشت…"), pause(3), say("تَک‌تَکِ عَضُله‌هایِ کِنارِ سُتونِ فِقَرات، رَها."), pause(10),
    say("دَست‌ها…"), pause(3), say("اَنگُشتان…"), pause(3), say("ساعِدها…"), pause(3),
    say("بازوها…"), pause(3), say("شانه‌ها."), pause(3),
    say("بُگذارید شانه‌ها پایین بیفتَند. سَنگین… شُل…"), pause(10),
    say("گَردَن…"), pause(3), say("فَک."), pause(2), say("فَک را شُل کُنید، دَندان‌ها کَمی اَز هَم فاصِله بِگیرَند."), pause(6),
    say("صورَت…"), pause(3), say("گونه‌ها…"), pause(3), say("چَشم‌ها، آسوده پُشتِ پِلک‌هایِ بَسته…"), pause(3),
    say("پیشانی، صاف و گُشاده."), pause(8),
    say("حالا تَمامِ بَدَنِتان آرام اَست، اَز نوکِ پا تا بالایِ سَر."), pause(2),
    say("سَنگین، گَرم و ساکِن."), pause(15),
    say("حالا اَز تَهِ دِل، با عِشق، هَمان‌طور کِه فَرزَند با مادَرَش حَرف می‌زَنَد،"), pause(1),
    say("رو بِه مادَرِ اِلهی‌مان می‌کُنیم."), pause(2),
    say("دَر دِل، هَمراهِ مَن تِکرار کُنید."), pause(4),
    say("مادَرِ اِلهی…"), pause(4),
    say("مادَرَم، با تَمامِ وُجودَم اَز تو می‌خواهَم…"), pause(5),
    say("اِمشَب مَرا آگاهانه اَز بَدَنَم بیرون بِبَر."), pause(5),
    say("بِه مَن بیاموز، راهْنَمایی‌اَم کُن، آنچه را بایَد بِدانَم بِه مَن نِشان بِدِه."), pause(5),
    say("و وَقتی بیرون اَز بَدَنَم هَستَم… بُگذار بِدانَم کِه بیرونَم."), pause(5),
    say("بُگذار وَقتی بَرمی‌گَردَم، هَمه‌چیز را بِه یاد بیاوَرَم."), pause(10),
    say("حالا دَرخواست را رَها کُنید. بِه آن نَچَسبید. او شِنیده اَست."), pause(15),
]


# Sleep 1 on its own is the same script, but all whispered, slower and with
# longer silences, to bring on sleepiness. (The full meditation keeps PART_1.)
def sleepy(steps, pause_scale: float = 1.4):
    out = []
    for kind, value, volume in steps:
        if kind == "say":
            out.append(whisper(value, volume))
        elif kind == "pause":
            out.append(pause(value * pause_scale))
        else:
            out.append((kind, value, volume))
    return out


def ham_sah_part(cycles: int = 60, closing: bool = True):
    steps = [
        pause(2),
        say("حالا با مانترای هام‌ساه نفس می‌کشیم."), pause(3),
        say("آرام و عمیق از راه بینی نفس را به درون می‌کشیم،"), pause(1),
        say("و در درون، بی‌صدا، می‌گوییم:"), pause(0.5), whisper("هاااممم."), pause(2),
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
    # Wordless breaths (8 s each; 60 = about 8 minutes), each "Saah" a little quieter,
    # with one whispered reminder half way through.
    for index in range(cycles):
        volume = 0.9 - 0.8 * index / (cycles - 1)  # 0.9 -> 0.1
        steps += [pause(6), sah(volume), pause(2)]
        if index == cycles // 2:
            steps += [pause(2), whisper("خواب‌آلودگی دارد می‌آید. بگذارید بیاید. سوارش شوید… درون بیدار بمانید…", 0.5), pause(3)]
    if closing:
        steps += [
            pause(4),
            whisper("حالا خودتان ادامه دهید… و بگذارید خواب شما را ببرد… بیدار.", 0.4),
            pause(10),
        ]
    return steps


# Full meditation: after relaxation and Ham-Sah, deepen the drowsiness, then
# suggest leaving the body three times, each softer, since peak drowsiness
# comes at a different moment for each listener.
DEEPEN = [
    pause(4),
    say("حالا نفس را رها کنید. بگذارید خودش بیاید و برود.", 0.55), pause(8),
    say("بدنتان سنگین است… خیلی سنگین… انگار در تخت فرو رفته.", 0.55), pause(12),
    say("خواب‌آلودگی آرام‌آرام بیشتر می‌شود. بگذارید بیاید.", 0.55), pause(10),
    say("اما شما، درون، بیدار بمانید. سوار بر خواب شوید، نه اینکه خواب سوار شما شود.", 0.55), pause(12),
    say("به صدای نرم جیرجیرک‌ها گوش کنید… همان صدای ظریف… بگذارید شما را با خود ببرد.", 0.55), pause(25),
    whisper("به هیچ چیز فکر نکنید… فقط لحظهٔ میان بیداری و خواب را تماشا کنید.", 0.45), pause(30),
    whisper("اگر فکری آمد… آرام رهایش کنید.", 0.45), pause(40),
]

EXIT_1 = [
    whisper("حالا… در همین خواب‌آلودگی… بدون فکر کردن… آرام از تخت برخیزید.", 0.4), pause(3),
    whisper("نرم، مثل یک سایه… بدن فیزیکی همان‌جا دراز کشیده می‌ماند.", 0.4), pause(4),
    whisper("انگشت دستتان را بکشید.", 0.4), pause(3),
    whisper("اگر انگشت کش آمد… شما بیرون از بدن هستید.", 0.4), pause(4),
    whisper("یک جهش کوچک کنید، با نیت پرواز.", 0.4), pause(3),
    whisper("اگر شناور شدید… در کالبد آسترال هستید. آرام بیرون بروید و از مادرِ الهی بخواهید راهنمایی‌تان کند.", 0.4), pause(5),
    whisper("اگر هنوز در بدن هستید، اشکالی ندارد. دوباره دراز بکشید، آرام بمانید… و بگذارید خواب بیاید.", 0.4), pause(300),
]

EXIT_2 = [
    whisper("باز هم… بدون فکر… آرام برخیزید.", 0.32), pause(3),
    whisper("انگشتتان را بکشید… اگر کش آمد، بیرون هستید.", 0.32), pause(3),
    whisper("یک جهش کوچک… و شناور شوید.", 0.32), pause(360),
]

EXIT_3 = [
    whisper("برخیزید… انگشت را بکشید… پرواز کنید.", 0.25), pause(240),
]


def full_meditation():
    return (PART_1 + [mark("relaxed")] + ham_sah_part(cycles=40, closing=False)
            + [mark("after_ham_sah")] + DEEPEN
            + [mark("exit_1")] + EXIT_1 + [mark("exit_2")] + EXIT_2 + [mark("exit_3")] + EXIT_3)


# Each section of the full meditation is also saved on its own (voice only),
# cut from the same finished voice track so it keeps the same levels, and
# offered for mixing in the Mini App. Part 1 is the same as Sleep 1.
# (start mark, end mark or None for the end, filename, title)
FULL_SECTIONS = [
    ("relaxed", "after_ham_sah", "guide/Ham-Sah (short).mp3", "Astral 2 - Ham-Sah (short)"),
    ("after_ham_sah", "exit_1", "guide/Deepening.mp3", "Astral 3 - Deepening"),
    ("exit_1", "exit_2", "guide/Astral 4 - Exit 1 (rise, pull finger).mp3", "Astral 4 - Exit 1 (rise, pull finger)"),
    ("exit_2", "exit_3", "guide/Astral 5 - Exit 2.mp3", "Astral 5 - Exit 2"),
    ("exit_3", None, "guide/Astral 6 - Exit 3.mp3", "Astral 6 - Exit 3"),
]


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

# Guided imagination, each a stand-alone resource for mixes, over its own
# ElevenLabs ambience. Slow, with long rests, and softer towards the end.
TEMPLE = [
    pause(3),
    say("حالا در خیال، خودتان را در دامنهٔ کوهی آرام ببینید."), pause(4),
    say("هوا پاک و خنک است. آسمان، صاف و روشن."), pause(6),
    say("راهی سنگی، آرام به بالا می‌رود."), pause(2),
    say("قدم‌به‌قدم بالا می‌روید… بی‌عجله… با هر قدم سبک‌تر."), pause(10),
    say("در دوردست، معبدی سپید و نورانی پیدا می‌شود، در میان سکوت کوه."), pause(8),
    say("صدای نرم کاسه‌های تبتی و زنگ‌ها را از دور می‌شنوید."), pause(10),
    say("به درِ معبد می‌رسید."), pause(2),
    say("پیش از ورود، می‌ایستید… و با فروتنی سر خم می‌کنید."), pause(8),
    say("در، آرام باز می‌شود."), pause(2),
    say("درون، نوری نرم و طلایی همه‌جا را پر کرده است."), pause(6),
    say("بوی خوش عود در هوا پیچیده. سنگ کف معبد زیر پاهایتان خنک و صاف است."), pause(10),
    say("در میانهٔ معبد، شعله‌ای آرام می‌سوزد. کنارش می‌نشینید."), pause(10),
    say("سکوت این‌جا زنده است… پر از حضور.", 0.8), pause(12),
    say("قلبتان را به این حضور بسپارید. چیزی نخواهید. فقط باشید.", 0.8), pause(20),
    whisper("اگر استادی یا راهنمایی نزدیک شد، با احترام سلام کنید… و گوش بسپارید.", 0.7), pause(20),
    whisper("در دل، از مادرِ الهی بخواهید که شما را در این معبد بپذیرد و به شما بیاموزد.", 0.7), pause(30),
    whisper("بمانید… در همین نور… در همین سکوت.", 0.6), pause(45),
    whisper("این معبد همیشه در درون شماست. هر شب می‌توانید به آن بازگردید.", 0.55), pause(30),
]

JUNGLE = [
    pause(3),
    say("حالا تصور کنید در جنگلی سبز و انبوه قدم می‌زنید."), pause(6),
    say("نور خورشید از لابه‌لای برگ‌ها می‌تابد و روی زمین لکه‌های طلایی می‌اندازد."), pause(8),
    say("خاک نرم و نمناک زیر پاهایتان است. بوی برگ و باران در هوا پیچیده."), pause(10),
    say("پرنده‌ها آرام آواز می‌خوانند. برگ‌ها با نسیم زمزمه می‌کنند."), pause(10),
    say("با هر دم، هوای تازهٔ جنگل وارد سینه‌تان می‌شود…"), pause(4),
    say("و با هر بازدم، خستگی بیرون می‌رود."), pause(10),
    say("درختان کهن، بلند و استوار، گرداگرد شما ایستاده‌اند. حضورشان آرام است و نگهبان."), pause(10),
    say("دستتان را روی تنهٔ درختی بگذارید."), pause(3),
    say("پوستهٔ زبرش را حس کنید… و زندگی‌ای که آرام درونش جریان دارد."), pause(12),
    say("کمی آن‌طرف‌تر، صدای جویباری می‌آید. به سمتش می‌روید.", 0.8), pause(10),
    say("آب زلال از روی سنگ‌ها می‌گذرد. کنارش می‌نشینید.", 0.8), pause(10),
    whisper("دستتان را در آب خنک فرو ببرید… و حس کنید که سبک می‌شوید.", 0.7), pause(20),
    whisper("این‌جا هیچ عجله‌ای نیست. جنگل شما را در آغوش گرفته است.", 0.65), pause(30),
    whisper("بمانید… و بگذارید صدای جنگل شما را با خود ببرد.", 0.6), pause(60),
]

SEA = [
    pause(3),
    say("حالا تصور کنید در ساحلی آرام هستید، هنگام غروب."), pause(6),
    say("شنِ نرم و گرم زیر پاهایتان است."), pause(6),
    say("دریا آرام است. موج‌ها نرم می‌آیند… و نرم بازمی‌گردند."), pause(10),
    say("با موج‌ها نفس بکشید."), pause(3),
    say("موج می‌آید… دم."), pause(5), say("موج برمی‌گردد… بازدم."), pause(6),
    say("موج می‌آید… دم."), pause(5), say("موج برمی‌گردد… بازدم."), pause(10),
    say("نسیم خنک و نمکین دریا صورتتان را نوازش می‌کند."), pause(8),
    say("آسمان به رنگ طلایی و صورتی درآمده است."), pause(10),
    say("آرام به سمت آب می‌روید. آب خنک به پاهایتان می‌رسد.", 0.85), pause(10),
    say("در آب دراز می‌کشید. دریا شما را نگه می‌دارد… سبک… شناور…", 0.8), pause(15),
    whisper("موج‌ها شما را آرام بالا و پایین می‌برند… مثل گهواره.", 0.7), pause(20),
    whisper("هر موج، کمی از سنگینی بدن را با خود می‌برد.", 0.65), pause(25),
    whisper("حالا تمام وجودتان سبک است، مثل پَری روی آب.", 0.6), pause(30),
    whisper("بمانید… شناور… در آرامش دریا.", 0.55), pause(60),
]

SAH_TEXT = "[whispers] ساه"

# ElevenLabs sound effects (30 s seamless loops), looped under the voice.
WATER_SFX = "Gentle flowing stream over smooth stones with soft distant birdsong in a calm forest, peaceful, steady"
TEMPLE_SFX = ("Calm temple ambience: warm continuous singing bowl drones with gentle distant bells, "
              "soft and steady, no voices, no rhythm")
JUNGLE_SFX = ("Peaceful lush forest ambience: gentle birdsong, soft rustling leaves in a breeze, "
              "a small distant stream, calm, no loud animals")
SEA_SFX = "Gentle calm ocean waves slowly rolling onto a sandy beach at dusk, soft and relaxing, no seagulls"


def ambience(sfx: str, lufs: float = -36) -> dict:
    return {"sfx": sfx, "start": 0, "length": None, "loop": True, "lufs": lufs, "fade_in": 8, "fade_out": 30}

# Background tracks mixed under the voice.
# start: 0 or the name of a mark(); length: seconds, or None to run to the end.
# loop: repeat the file to fill the length (otherwise it plays once).
# gain_db: a fixed gain; lufs: instead, level the file to this loudness.
CRICKETS = {"path": os.path.join(AUDIO_DIR, "Background", "Crickets.mp3"), "start": "after_ham_sah", "length": None,
            "loop": True, "gain_db": -16, "fade_in": 30, "fade_out": 180}
# FA RA ON is much louder than the crickets (-12 vs -24 LUFS), hence the lower gain.
FA_RA_ON = {"path": os.path.join(AUDIO_DIR, "Mantras", "FA RA ON (2).mp3"), "start": "after_ham_sah", "length": 600,
            "loop": True, "gain_db": -30, "fade_in": 30, "fade_out": 60}

# A prayer from audio/Prayers plays under the Ham-Sah breathing, once,
# cut to 12 minutes if it is longer. Choose it with --prayer.
PRAYERS_DIR = os.path.join(AUDIO_DIR, "Prayers")
PRAYER_MAX_SECONDS = 720
DEFAULT_PRAYER = "Lord's Prayer (Abwoon D'bashmaya).mp3"


def water_bed(prayer_seconds: float) -> dict:
    """Water and nature under the rest of Ham-Sah once the prayer has finished."""
    return {"sfx": WATER_SFX, "start": "relaxed", "offset": max(0.0, prayer_seconds - 5), "end": "after_ham_sah", "length": None,
            "loop": True, "lufs": -38, "fade_in": 10, "fade_out": 20}


def prayer_bed(filename: str) -> dict:
    return {"path": os.path.join(PRAYERS_DIR, filename), "start": "relaxed", "length": PRAYER_MAX_SECONDS,
            "loop": False, "lufs": -34, "fade_in": 5, "fade_out": 30}


def list_prayers() -> list:
    return sorted(f for f in os.listdir(PRAYERS_DIR) if f.lower().endswith((".mp3", ".m4a", ".wav", ".ogg")))

# key: (filename, title, steps, add to Mini App manifest, background tracks)
# Files in the manifest are saved in audio/ for mixing; the rest in output/.
# Before sleep: the opening line once, then the affirmation whispered slowly,
# phrase by phrase, a little quieter each round.
BEFORE_SLEEP_PHRASES = [
    "الان من اینجا هستم.",
    "تا لحظاتی دیگر، این بدن به خواب خواهد رفت…",
    "و من در جای دیگری خواهم بود؛ در مکانی دیگر.",
    "بنابراین، من خودم را می‌یابم.",
    "من باید به خاطر بیاورم…",
    "که بدن فیزیکی را اینجا ترک کرده‌ام.",
    "در این رختخواب می‌خوابم…",
    "و استراحت می‌کنم.",
]


def before_sleep(rounds: int = 7):
    steps = [pause(2), whisper("اگر زمانی‌که در رختخواب چشمانتان را می‌بندید، به خود بگویید:"), pause(4)]
    for r in range(rounds):
        volume = 1.0 - 0.35 * r / (rounds - 1)
        for phrase in BEFORE_SLEEP_PHRASES:
            steps += [whisper(phrase, volume), pause(1.8)]
        steps.append(pause(6))
    return steps


PARTS = {
    "1": ("guide/Relaxation and Supplication.mp3", "Sleep 1 - Relaxation and Supplication", lambda: sleepy(PART_1), True, []),
    "2": ("guide/Ham-Sah(long).mp3", "Sleep 2 - Ham-Sah", ham_sah_part, True, []),
    "morning": ("Morning Retrospection.mp3", "Morning Retrospection", lambda: MORNING, False, []),
    "full": ("Full Astral Meditation.mp3", "Full Astral Meditation", full_meditation, False, [CRICKETS, FA_RA_ON]),
    "temple": ("Imagination/Imagination - Spiritual Temple.mp3", "Imagination - Spiritual Temple", lambda: TEMPLE, True,
               [ambience(TEMPLE_SFX)]),
    "jungle": ("Imagination/Imagination - Jungle.mp3", "Imagination - Jungle", lambda: JUNGLE, True, [ambience(JUNGLE_SFX)]),
    "sea": ("Imagination/Imagination - Calm Sea.mp3", "Imagination - Calm Sea", lambda: SEA, True, [ambience(SEA_SFX)]),
    "before": ("guide/reminding_before_sleep.mp3", "Before Sleep", before_sleep, True, [ambience(WATER_SFX, lufs=-38)]),
    # The prayer and water beds are added in main() from --prayer.
}


# Parts spoken slower than the voice's own pace (1.0 = unchanged).
TEMPO = {"1": 0.9}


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


def sound_effect(client: httpx.Client, prompt: str, seconds: float = 30) -> str:
    """Return the path of a cached seamless-loop sound effect, calling ElevenLabs if needed."""
    model = "eleven_text_to_sound_v2"
    key = hashlib.sha256(json.dumps(["sfx", model, prompt, seconds]).encode()).hexdigest()[:20]
    path = os.path.join(CACHE_DIR, f"sfx-{key}.mp3")
    if os.path.isfile(path):
        return path
    response = client.post(
        f"{API}/sound-generation",
        params={"output_format": "mp3_44100_128"},
        json={"text": prompt, "duration_seconds": seconds, "prompt_influence": 0.4, "loop": True, "model_id": model},
        timeout=180,
    )
    if response.status_code != 200:
        raise SystemExit(f"ElevenLabs sound error {response.status_code}: {response.text[:400]}")
    with open(path, "wb") as file:
        file.write(response.content)
    print(f"  generated sound: {prompt[:50]}")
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


def file_duration(path: str) -> float:
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout.strip())


def file_loudness(path: str) -> float:
    stderr = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    return float(json.loads(stderr[stderr.rindex("{"):stderr.rindex("}") + 1])["input_i"])


def build(client: httpx.Client, steps: list, output_path: str, beds: list | None = None,
          sections: list | None = None, tempo: float = 1.0) -> float:
    sah_clip = trim_silence(decode(synthesize(client, SAH_TEXT)))
    out = array.array("h")
    marks = {}
    for kind, value, volume in steps:
        if kind == "mark":
            marks[value] = len(out) / RATE
        elif kind == "pause":
            out.extend(array.array("h", bytes(2 * int(RATE * value))))
        elif kind == "sah":
            out.extend(scaled(sah_clip, volume))
        else:
            tag = "[whispers]" if kind == "whisper" else DELIVERY
            clip = trim_silence(decode(synthesize(client, tts_text(value, tag))))
            out.extend(clip if volume == 1.0 else scaled(clip, volume))

    # Slower speech (atempo keeps the pitch); marks and duration stretch with it.
    duration = len(out) / RATE / tempo
    marks = {name: seconds / tempo for name, seconds in marks.items()}
    slow = f"atempo={tempo}," if tempo != 1.0 else ""
    raw_path = output_path + ".raw"
    voice_path = output_path + ".voice.wav"
    with open(raw_path, "wb") as file:
        file.write(out.tobytes())
    raw_input = ["-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", raw_path]
    try:
        # Quiet master at -24 LUFS with one fixed gain (two-pass, linear), so the
        # fading breaths and soft whispers keep their relative levels.
        target = "I=-24:TP=-3:LRA=20"
        measure = subprocess.run(
            ["ffmpeg", "-hide_banner", "-y", *raw_input,
             "-af", f"{slow}lowpass=f=9000,loudnorm={target}:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        ).stderr
        stats = json.loads(measure[measure.rindex("{"):measure.rindex("}") + 1])
        loudnorm = (
            f"loudnorm={target}:linear=true:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
            f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}"
        )
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *raw_input, "-af", f"{slow}lowpass=f=9000,{loudnorm}",
             "-ar", str(RATE), voice_path],
            check=True,
        )

        mp3 = ["-ar", str(RATE), "-ac", "1", "-codec:a", "libmp3lame", "-b:a", "128k"]
        for start_mark, end_mark, filename, title in sections or []:
            start = marks[start_mark]
            end = marks[end_mark] if end_mark else duration
            path = os.path.join(AUDIO_DIR, filename)
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", voice_path,
                 "-af", f"atrim={start:.3f}:{end:.3f},asetpts=PTS-STARTPTS", *mp3, path],
                check=True,
            )
            print(f"  section {filename} ({(end - start) / 60:.1f} min)")
        encode = [*mp3, output_path]
        if beds:
            inputs, chains, labels = [], [], ["[0:a]"]
            index = 0
            for bed in beds:
                bed_path = sound_effect(client, bed["sfx"]) if "sfx" in bed else bed["path"]
                start = marks[bed["start"]] if isinstance(bed["start"], str) else float(bed["start"])
                start += bed.get("offset", 0)
                stop = marks[bed["end"]] if bed.get("end") else duration
                length = min(bed["length"] or stop - start, stop - start)
                if length < 10:
                    continue  # e.g. the prayer outlasts Ham-Sah, so no water is needed
                index += 1
                fade_out = bed["fade_out"]
                if bed["loop"]:
                    inputs += ["-stream_loop", "-1", "-i", bed_path]
                else:
                    inputs += ["-i", bed_path]
                    own = file_duration(bed_path)
                    if own <= length:
                        length, fade_out = own, min(3, own / 2)  # plays whole: only a short tail fade
                gain = bed["lufs"] - file_loudness(bed_path) if "lufs" in bed else bed["gain_db"]
                chains.append(
                    f"[{index}:a]aformat=channel_layouts=mono,aresample={RATE},atrim=duration={length:.3f},"
                    f"asetpts=PTS-STARTPTS,volume={gain:.2f}dB,afade=t=in:d={bed['fade_in']},"
                    f"afade=t=out:st={max(0.0, length - fade_out):.3f}:d={fade_out},"
                    f"adelay={int(start * 1000)}[bed{index}]"
                )
                labels.append(f"[bed{index}]")
            mix = f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0[out]"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", voice_path, *inputs,
                 "-filter_complex", ";".join(chains + [mix]), "-map", "[out]", *encode],
                check=True,
            )
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice_path, *encode], check=True)
    finally:
        for path in (raw_path, voice_path):
            if os.path.exists(path):
                os.remove(path)
    return duration


def sync_mini_app() -> None:
    """Refresh the Mini App's track list and previews from the folders in audio/."""
    subprocess.run([sys.executable, os.path.join(BASE_DIR, "scripts", "sync_audio.py")], check=True)


def make_ambience_file(client: httpx.Client, sfx: str, filename: str, title: str,
                       seconds: float = 600, lufs: float = -30) -> None:
    """A 10-minute background for the Mini App, looped from one ElevenLabs sound effect."""
    source = sound_effect(client, sfx)
    path = os.path.join(AUDIO_DIR, filename)
    gain = lufs - file_loudness(source)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", source,
         "-af", f"atrim=duration={seconds},volume={gain:.2f}dB,alimiter=limit=0.5:attack=0.5:release=80:level=false,"
                f"afade=t=in:d=5,afade=t=out:st={seconds - 10}:d=10",
         "-ar", str(RATE), "-ac", "1", "-codec:a", "libmp3lame", "-b:a", "128k", path],
        check=True,
    )
    print(f"Saved {path}")


def list_voices(client: httpx.Client) -> None:
    response = client.get(f"{API}/voices", timeout=60)
    response.raise_for_status()
    for voice in response.json().get("voices", []):
        labels = ", ".join(f"{k}: {v}" for k, v in (voice.get("labels") or {}).items())
        print(f"{voice['voice_id']}  {voice['name']}  ({labels})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list-voices", action="store_true")
    parser.add_argument("--only", choices=[*PARTS, "water"])
    parser.add_argument("--prayer", default=DEFAULT_PRAYER,
                        help="file in audio/Prayers to play under Ham-Sah in the full meditation")
    parser.add_argument("--list-prayers", action="store_true")
    args = parser.parse_args()

    if args.list_prayers:
        print("\n".join(list_prayers()))
        return
    if args.prayer not in list_prayers():
        sys.exit(f"Unknown prayer {args.prayer!r}. Choose one of:\n  " + "\n  ".join(list_prayers()))

    if not API_KEY:
        sys.exit("ELEVENLABS_API_KEY is missing: add it to .env")
    client = httpx.Client(headers={"xi-api-key": API_KEY})

    if args.list_voices:
        list_voices(client)
        return
    if not VOICE_ID:
        sys.exit("ELEVENLABS_VOICE_ID is missing: run with --list-voices and add one to .env")

    os.makedirs(CACHE_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not args.only or args.only == "water":
        make_ambience_file(client, WATER_SFX, "Background/Water and Nature.mp3", "Water and Nature")
        if args.only:
            sync_mini_app()
            return
    for key, (filename, title, steps, in_manifest, beds) in PARTS.items():
        if args.only and args.only != key:
            continue
        print(f"Building {filename} ...")
        output_path = os.path.join(AUDIO_DIR if in_manifest else OUTPUT_DIR, filename)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        if key == "full":
            prayer_seconds = min(file_duration(os.path.join(PRAYERS_DIR, args.prayer)), PRAYER_MAX_SECONDS)
            beds = beds + [prayer_bed(args.prayer), water_bed(prayer_seconds)]
            print(f"  prayer: {args.prayer}")
        duration = build(client, steps(), output_path, beds, FULL_SECTIONS if key == "full" else None,
                         tempo=TEMPO.get(key, 1.0))
        print(f"  saved {output_path} ({duration / 60:.1f} min)")
    sync_mini_app()


if __name__ == "__main__":
    main()
