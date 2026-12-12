"""Bot texts in Farsi and English, track titles, and Persian dates."""

DEFAULT_LANG = "fa"

# Keyboard buttons: one entry per action, in both languages.
BUTTONS = {
    "open": {"fa": "🧩 ساخت تمرین", "en": "🧩 Open Practice Creator"},
    "full": {"fa": "🌙 تمرین کامل آسترال", "en": "🌙 Full Astral Practice"},
    "create": {"fa": "🎵 ساخت فایل صوتی", "en": "🎵 Create Audio"},
    "cancel": {"fa": "❌ لغو", "en": "❌ Cancel"},
    "last": {"fa": "🔁 آخرین تمرین من", "en": "🔁 My last practice"},
    "remind": {"fa": "⏰ یادآور", "en": "⏰ Reminders"},
    "journal": {"fa": "📓 دفتر رؤیا", "en": "📓 Dream journal"},
    # The language button shows the other language.
    "lang": {"fa": "🌐 English", "en": "🌐 فارسی"},
}

TEXT = {
    "welcome": {
        "fa": (
            "🌙 به «تمرین آسترال» خوش آمدید\n\n"
            "🧩 تمرین خودتان را بسازید\n"
            "🌙 یا تمرین کامل آماده را گوش کنید\n"
            "⏰ با «یادآور»، هر شب تمرینتان سر ساعت می‌رسد و صبح، بازنگری خواب‌ها"
        ),
        "en": (
            "🌙 Welcome to Astral Practice\n\n"
            "🧩 Build your own practice\n"
            "🌙 or listen to the ready full practice\n"
            "⏰ With Reminders, your practice arrives every night on time, and a dream review each morning"
        ),
    },
    "use_buttons": {
        "fa": "از دکمه‌های پایین استفاده کنید 👇",
        "en": "Use the buttons below 👇",
    },
    "lang_set": {"fa": "زبان: فارسی ✓", "en": "Language: English ✓"},
    "menu_back": {"fa": "🏠 منوی اصلی پایین صفحه است 👇", "en": "🏠 The main menu is at the bottom 👇"},
    "selections_ready": {
        "fa": "✅ تمرین آماده است: {count} بخش، {minutes} دقیقه\n\n{lines}{extra}\n\n«🎵 ساخت فایل صوتی» را بزنید.",
        "en": "✅ Practice ready: {count} portion(s), {minutes} min\n\n{lines}{extra}\n\nTap \"🎵 Create Audio\".",
    },
    "whole_bg": {"fa": "\n🌌 پس‌زمینهٔ کل تمرین: {title}", "en": "\n🌌 Whole-mix background: {title}"},
    "overlap": {"fa": "\n↔️ هم‌پوشانی: {value}", "en": "\n↔️ Overlap: {value}"},
    "cancelled": {"fa": "لغو شد. به منوی اصلی برگشتید.", "en": "Cancelled. Back to the main menu."},
    "busy": {"fa": "⏳ فایل صوتی در حال ساخت است؛ چند لحظه صبر کنید.", "en": "⏳ Your audio is being made; please wait a moment."},
    "bad_selection": {
        "fa": "انتخاب‌ها خوانده نشد. لطفاً دوباره «ساخت تمرین» را باز کنید.",
        "en": "The selections could not be read. Please open the Creator again.",
    },
    "nothing_to_create": {
        "fa": "هنوز تمرینی انتخاب نشده. «🧩 ساخت تمرین» را بزنید، تمرینتان را بچینید و «تمام» را بزنید.",
        "en": "Nothing to create yet. Tap \"🧩 Open Practice Creator\", build your practice and press Done.",
    },
    "building": {"fa": "⏳ در حال ساخت فایل صوتی… {percent}٪", "en": "⏳ Building your audio… {percent}%"},
    "sending": {"fa": "📤 در حال ارسال…", "en": "📤 Sending…"},
    "build_failed": {
        "fa": "ساخت فایل صوتی انجام نشد. لطفاً دوباره امتحان کنید.",
        "en": "The audio could not be created. Please try again.",
    },
    "audio_title": {"fa": "تمرین آسترال – {date}", "en": "Astral Practice – {date}"},
    "performer": {"fa": "تمرین آسترال", "en": "Astral Practice"},
    "full_default": {
        "fa": "🌙 مدیتیشن کامل آسترال (۳۴ دقیقه)\nتا وقتی تمرین خودتان را نساخته‌اید، این تمرین شماست. برای ساختن تمرین خودتان «🧩 ساخت تمرین» را بزنید.",
        "en": "🌙 Full Astral Meditation (34 min)\nUntil you create your own, this is your practice. Tap \"🧩 Open Practice Creator\" to make your own.",
    },
    "full_caption": {
        "fa": "🌙 مدیتیشن کامل آسترال (۳۴ دقیقه)\nچشم‌ها را ببندید و همراه صدا پیش بروید. شب خوش ✨",
        "en": "🌙 Full Astral Meditation (34 min)\nClose your eyes and follow the voice. Good night ✨",
    },
    "full_title": {"fa": "مدیتیشن کامل آسترال", "en": "Full Astral Meditation"},
    # Reminders
    "remind_menu": {
        "fa": (
            "⏰ یادآورها\n\n"
            "🌙 تمرین شب: {night}\n"
            "☀️ بازنگری صبح: {morning}\n"
            "🕰 منطقهٔ زمانی: {tz}\n\n"
            "شب، آخرین تمرینتان فرستاده می‌شود (اگر هنوز تمرینی نساخته‌اید، مدیتیشن کامل آسترال). صبح، بازنگری صبحگاهی و پرسش دفتر رؤیا.\n"
            "منطقهٔ زمانی هنگام باز کردن «ساخت تمرین» از گوشی شما خوانده می‌شود."
        ),
        "en": (
            "⏰ Reminders\n\n"
            "🌙 Night practice: {night}\n"
            "☀️ Morning review: {morning}\n"
            "🕰 Time zone: {tz}\n\n"
            "At night you get your last practice (or the Full Astral Meditation if you have not made one yet). In the morning, the morning review and the dream journal question.\n"
            "The time zone is read from your phone when you open the Creator."
        ),
    },
    "off": {"fa": "خاموش", "en": "off"},
    "night_header": {"fa": "🌙 ساعت تمرین شب", "en": "🌙 Night practice time"},
    "morning_header": {"fa": "☀️ ساعت بازنگری صبح", "en": "☀️ Morning review time"},
    "off_button": {"fa": "❌ خاموش", "en": "❌ Off"},
    "night_message": {
        "fa": "🌙 وقت تمرین است. چراغ‌ها را خاموش کنید، به پشت دراز بکشید و گوش دهید.",
        "en": "🌙 Time for your practice. Lights off, lie on your back and listen.",
    },
    "morning_message": {
        "fa": "☀️ صبح بخیر… تکان نخورید. همین حالا کجا بودید؟",
        "en": "☀️ Good morning… don't move. Where were you just now?",
    },
    # Dream journal
    "journal_question": {"fa": "📓 دیشب چه چیزی به یاد دارید؟", "en": "📓 What do you remember from last night?"},
    "dream_none": {"fa": "😶 هیچ", "en": "😶 Nothing"},
    "dream_fragments": {"fa": "🌫 تکه‌هایی", "en": "🌫 Fragments"},
    "dream_clear": {"fa": "✨ رؤیای روشن", "en": "✨ Clear dream"},
    "dream_astral": {"fa": "🚀 خروج از بدن", "en": "🚀 Left the body"},
    "dream_saved": {"fa": "ثبت شد: {result}", "en": "Saved: {result}"},
    "encourage_none": {
        "fa": "اشکالی ندارد. امشب پیش از خواب از مادرِ الهی بخواهید که به یادتان بیاورد.",
        "en": "That's all right. Tonight, ask the Divine Mother before sleep to help you remember.",
    },
    "encourage_fragments": {
        "fa": "خوب است! تکه‌ها را بنویسید؛ با تمرین، بقیه هم برمی‌گردد.",
        "en": "Good! Write the fragments down; with practice the rest comes back.",
    },
    "encourage_clear": {
        "fa": "عالی! آن را با جزئیات بنویسید و نمادهایش را مطالعه کنید.",
        "en": "Wonderful! Write it in detail and study its symbols.",
    },
    "encourage_astral": {
        "fa": "🌟 بسیار عالی! همه‌چیز را همین حالا بنویسید، پیش از آنکه محو شود.",
        "en": "🌟 Excellent! Write everything down now, before it fades.",
    },
    "journal_summary": {
        "fa": "📓 دفتر رؤیا\n\nهفت روز گذشته (قدیم ← امروز):\n{week}\n\nسی روز گذشته:\n{month}\n\nثبت امروز:",
        "en": "📓 Dream journal\n\nLast 7 days (oldest → today):\n{week}\n\nLast 30 days:\n{month}\n\nLog today:",
    },
    "weekly_summary": {
        "fa": "📊 خلاصهٔ هفته\n\n{week}\n\n{month}\n\nادامه دهید؛ هر شب یک قدم.",
        "en": "📊 Your week\n\n{week}\n\n{month}\n\nKeep going; one step each night.",
    },
    "no_entries": {"fa": "هنوز چیزی ثبت نشده.", "en": "Nothing logged yet."},
}

DREAM_KEYS = ["none", "fragments", "clear", "astral"]
DREAM_EMOJI = {"none": "😶", "fragments": "🌫", "clear": "✨", "astral": "🚀"}

FA_TITLES = {
    "Sleep 1 - Relaxation and Supplication.mp3": "آرام‌سازی و درخواست",
    "Sleep 2 - Ham-Sah.mp3": "هام‌ساه (کامل)",
    "Astral 2 - Ham-Sah (short).mp3": "هام‌ساه (کوتاه)",
    "Astral 3 - Deepening.mp3": "عمیق‌تر شدن خواب‌آلودگی",
    "Astral 4 - Exit 1 (rise, pull finger).mp3": "خروج ۱ (برخیز، انگشت را بکش)",
    "Astral 5 - Exit 2.mp3": "خروج ۲",
    "Astral 6 - Exit 3.mp3": "خروج ۳",
    "Imagination - Spiritual Temple.mp3": "تصویرسازی: معبد معنوی",
    "Imagination - Jungle.mp3": "تصویرسازی: جنگل",
    "Imagination - Calm Sea.mp3": "تصویرسازی: دریای آرام",
    "Before Sleep.mp3": "پیش از خواب",
    "Prayers/Lord's Prayer (Abwoon D'bashmaya).mp3": "دعا: ای پدر ما (آبوون)",
    "Prayers/asma ol hosna.mp3": "دعا: اسماء الحسنی",
    "Prayers/دعای نور-ابوذر الحلواجی.mp3": "دعای نور (ابوذر الحلواجی)",
    "Crickets.mp3": "جیرجیرک‌ها",
    "FA RA ON (2).mp3": "مانترای فا را اون",
    "FA RA ON (subtle).mp3": "فا را اون (آرام)",
    "Klim Krishnaya (1).mp3": "مانترای کلیم کریشنایا",
    "MANTRAMS_PARA_SALIDAS_AL_ASTRAL.mp3": "مانتراهای خروج به آسترال",
    "MANTRAMS_PARA_SALIDAS_AL_ASTRAL (edited).mp3": "مانتراهای خروج به آسترال",
    "Mantra RUSTI (5 min).mp3": "مانترای روستی (۵ دقیقه)",
    "Mantra TAI RE RE RE (5 min).mp3": "مانترای تای ر ر ر (۵ دقیقه)",
    "Mantra FA RA ON (5 min).mp3": "مانترای فا را اون (۵ دقیقه)",
    "Mantra LA RA (5 min).mp3": "مانترای لا را (۵ دقیقه)",
    "soothe_a_crying_baby_Surah_An_Najm_تهدئة_طفل_يبكي_مع_سورة_النجم.mp3": "آرامش کودک (سورهٔ نجم)",
    "Water and Nature.mp3": "آب و طبیعت",
}

FA_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
             "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def text(key: str, lang: str, **values) -> str:
    entry = TEXT[key]
    return entry.get(lang, entry["en"]).format(**values)


def button(key: str, lang: str) -> str:
    return BUTTONS[key].get(lang, BUTTONS[key]["en"])


def fa_digits(value) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def digits(value, lang: str) -> str:
    return fa_digits(value) if lang == "fa" else str(value)


def track_title(name: str, lang: str) -> str:
    import os
    if lang == "fa" and name in FA_TITLES:
        return FA_TITLES[name]
    return os.path.splitext(os.path.basename(str(name)))[0]


def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d_m[gm - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        return jy, 1 + days // 31, 1 + days % 31
    return jy, 7 + (days - 186) // 30, 1 + (days - 186) % 30


def date_label(day, lang: str) -> str:
    """'۲۱ آذر ۱۴۰۵' in Farsi, '12 Dec 2026' in English."""
    if lang == "fa":
        jy, jm, jd = gregorian_to_jalali(day.year, day.month, day.day)
        return f"{fa_digits(jd)} {FA_MONTHS[jm - 1]} {fa_digits(jy)}"
    return day.strftime("%-d %b %Y")
