const tg = window.Telegram?.WebApp;
tg?.ready();
tg?.expand();

// ---------------------------------------------------------------- language

const params = new URLSearchParams(location.search);
let lang = params.get("lang") === "en" ? "en" : params.get("lang") === "fa" ? "fa" : localStorage.getItem("lang") || "fa";

const UI = {
  en: {
    eyebrow: "Astral practice",
    title: "Build your night practice",
    presets: "Ready-made practices",
    presetsHint: "Tap one to load it, then change anything you like.",
    addPortion: "Add a portion",
    mainAudio: "Main audio",
    background: "Background",
    addToTimeline: "＋ Add to timeline",
    addHint: "Background volume and looping can be changed in the timeline.",
    timeline: "Timeline",
    wholeBg: "Background for the whole mix",
    wholeBgHint: "Plays under the whole timeline, e.g. Crickets under everything.",
    volume: "Volume",
    loopWhole: "Loop for the whole mix",
    overlap: "Track overlap / backfade",
    none: "None",
    sec30: "30 seconds",
    min2: "2 minutes",
    done: "Done – return to Telegram",
    chooseMain: "Choose the main audio…",
    noBackground: "No background",
    chooseMainFirst: "Choose the main audio first.",
    full: "The timeline holds up to 8 portions.",
    empty: "No portions yet. Tap a ready-made practice or add a portion.",
    nothingToPreview: "Choose an audio first, then press ▶.",
    previewFailed: "This preview could not be played.",
    bgForPortion: "Background for this portion",
    bgVolume: "Background volume",
    loopPortion: "🔁 Repeat the background ({bg}) until this portion ends ({main})",
    remove: "Remove",
    with: "with",
    addOne: "Add at least one portion.",
    returning: "Returning to Telegram…",
    openInTelegram: "Open this page inside Telegram to return your selections.",
    langButton: "فارسی",
    min: "min",
    portions: "portions",
  },
  fa: {
    eyebrow: "تمرین آسترال",
    title: "تمرین شبانه‌تان را بسازید",
    presets: "تمرین‌های آماده",
    presetsHint: "یکی را بزنید تا بارگذاری شود؛ بعد هر چیزی را که خواستید تغییر دهید.",
    addPortion: "افزودن بخش",
    mainAudio: "صدای اصلی",
    background: "پس‌زمینه",
    addToTimeline: "＋ افزودن به خط زمان",
    addHint: "بلندی صدای پس‌زمینه و تکرار آن را در خط زمان می‌توانید تغییر دهید.",
    timeline: "خط زمان",
    wholeBg: "پس‌زمینه برای کل تمرین",
    wholeBgHint: "زیر همهٔ خط زمان پخش می‌شود؛ مثلاً جیرجیرک‌ها زیر همه‌چیز.",
    volume: "بلندی صدا",
    loopWhole: "تکرار در تمام تمرین",
    overlap: "هم‌پوشانی بخش‌ها",
    none: "هیچ",
    sec30: "۳۰ ثانیه",
    min2: "۲ دقیقه",
    done: "تمام – بازگشت به تلگرام",
    chooseMain: "صدای اصلی را انتخاب کنید…",
    noBackground: "بدون پس‌زمینه",
    chooseMainFirst: "اول صدای اصلی را انتخاب کنید.",
    full: "خط زمان حداکثر ۸ بخش دارد.",
    empty: "هنوز بخشی نیست. یک تمرین آماده را بزنید یا بخشی اضافه کنید.",
    nothingToPreview: "اول یک صدا انتخاب کنید، بعد ▶ را بزنید.",
    previewFailed: "این پیش‌نمایش پخش نشد.",
    bgForPortion: "پس‌زمینهٔ این بخش",
    bgVolume: "بلندی پس‌زمینه",
    loopPortion: "🔁 تکرار پس‌زمینه ({bg}) تا پایان این بخش ({main})",
    remove: "حذف",
    with: "همراه",
    addOne: "دست‌کم یک بخش اضافه کنید.",
    returning: "در حال بازگشت به تلگرام…",
    openInTelegram: "این صفحه را داخل تلگرام باز کنید تا انتخاب‌ها برگردد.",
    langButton: "English",
    min: "دقیقه",
    portions: "بخش",
  },
};
const t = (key) => UI[lang][key] ?? UI.en[key] ?? key;

const FA_TITLES = {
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
  "guide_Ostad.mp3": "راهنمای استاد",
  "Lord's Prayer (Abwoon D'bashmaya).mp3": "دعا: ای پدر ما (آبوون)",
  "asma ol hosna.mp3": "دعا: اسماء الحسنی",
  "دعای نور-ابوذر الحلواجی.mp3": "دعای نور (ابوذر الحلواجی)",
  "Crickets.mp3": "جیرجیرک‌ها",
  "FA RA ON (2).mp3": "مانترای فا را اون",
  "FA RA ON (subtle).mp3": "فا را اون (آرام)",
  "Klim Krishnaya (1).mp3": "مانترای کلیم کریشنایا",
  "MANTRAMS_PARA_SALIDAS_AL_ASTRAL (edited).mp3": "مانتراهای خروج به آسترال",
  "Mantra RUSTI (5 min).mp3": "مانترای روستی (۵ دقیقه)",
  "Mantra TAI RE RE RE (5 min).mp3": "مانترای تای ر ر ر (۵ دقیقه)",
  "Mantra FA RA ON (5 min).mp3": "مانترای فا را اون (۵ دقیقه)",
  "Mantra LA RA (5 min).mp3": "مانترای لا را (۵ دقیقه)",
  "najm.mp3": "سورهٔ نجم",
  "Water and Nature.mp3": "آب و طبیعت",
};
// Group names for the folders in audio/; a new folder shows its own name.
const GROUP_LABELS = {
  guide: { en: "Meditation guide", fa: "راهنمای مدیتیشن" },
  Imagination: { en: "Imagination", fa: "تصویرسازی" },
  Prayers: { en: "Prayers", fa: "دعاها" },
  Quran: { en: "Quran", fa: "قرآن" },
  Mantras: { en: "Mantras", fa: "مانتراها" },
  Background: { en: "Background sounds", fa: "صداهای پس‌زمینه" },
  Other: { en: "Other", fa: "سایر" },
};
const groupLabel = (group) => GROUP_LABELS[group]?.[lang] || group;
// Farsi titles are matched by file name, so moving a file between folders keeps it.
const fileName = (name) => name.split("/").pop();
const titleOf = (name) => {
  const track = tracks.find((x) => x.name === name);
  return (lang === "fa" && FA_TITLES[fileName(name)]) || track?.title || fileName(name);
};

// ---------------------------------------------------------------- presets

// Ready-made practices. Backgrounds and volumes match the finished files.
// Background volume: 100% = loudness-matched, clearly under the voice, for any file.
const CRICKETS = { name: "Background/Crickets.mp3", volume: 60, loop: true };
const WATER = { name: "Background/Water and Nature.mp3", volume: 70, loop: true };
const LORDS_PRAYER = { name: "Prayers/Lord's Prayer (Abwoon D'bashmaya).mp3", volume: 120, loop: false };
const PRESETS = [
  {
    icon: "🌙",
    title: { en: "Full Astral Meditation", fa: "مدیتیشن کامل آسترال" },
    desc: { en: "Relaxation, Ham-Sah with a prayer, three exits", fa: "آرام‌سازی، هام‌ساه با دعا، سه بار خروج" },
    portions: [
      { name: "guide/Sleep 1 - Relaxation and Supplication.mp3" },
      { name: "guide/Astral 2 - Ham-Sah (short).mp3", bg: LORDS_PRAYER },
      { name: "guide/Astral 3 - Deepening.mp3", bg: CRICKETS },
      { name: "guide/Astral 4 - Exit 1 (rise, pull finger).mp3", bg: CRICKETS },
      { name: "guide/Astral 5 - Exit 2.mp3", bg: CRICKETS },
      { name: "guide/Astral 6 - Exit 3.mp3", bg: CRICKETS },
    ],
  },
  {
    icon: "🕉",
    title: { en: "Quick Ham-Sah", fa: "هام‌ساه سریع" },
    desc: { en: "Relaxation, then Ham-Sah over a prayer", fa: "آرام‌سازی، سپس هام‌ساه همراه دعا" },
    portions: [
      { name: "guide/Sleep 1 - Relaxation and Supplication.mp3" },
      { name: "guide/Astral 2 - Ham-Sah (short).mp3", bg: LORDS_PRAYER },
    ],
  },
  {
    icon: "🌊",
    title: { en: "Sea & Sleep", fa: "دریا و خواب" },
    desc: { en: "Floating on a calm sea, then the first exit", fa: "شناور روی دریای آرام، سپس خروج اول" },
    portions: [
      { name: "guide/Sleep 1 - Relaxation and Supplication.mp3" },
      { name: "Imagination/Imagination - Calm Sea.mp3" },
      { name: "guide/Astral 3 - Deepening.mp3", bg: WATER },
      { name: "guide/Astral 4 - Exit 1 (rise, pull finger).mp3", bg: WATER },
    ],
  },
  {
    icon: "🌲",
    title: { en: "Forest Ham-Sah", fa: "هام‌ساه در جنگل" },
    desc: { en: "A walk in the forest, then Ham-Sah by the stream", fa: "قدم در جنگل، سپس هام‌ساه کنار جویبار" },
    portions: [
      { name: "guide/Sleep 1 - Relaxation and Supplication.mp3" },
      { name: "Imagination/Imagination - Jungle.mp3" },
      { name: "guide/Astral 2 - Ham-Sah (short).mp3", bg: WATER },
    ],
  },
  {
    icon: "🙏",
    title: { en: "Prayer & Relaxation", fa: "دعا و آرامش" },
    desc: { en: "Relaxation, a prayer by the water, the temple", fa: "آرام‌سازی، دعا کنار آب، معبد" },
    portions: [
      { name: "guide/Sleep 1 - Relaxation and Supplication.mp3" },
      { name: "Prayers/Lord's Prayer (Abwoon D'bashmaya).mp3", volume: 35, bg: WATER },
      { name: "Imagination/Imagination - Spiritual Temple.mp3" },
    ],
  },
];

// ---------------------------------------------------------------- state

let tracks = [];
let sequence = [];
const $ = (selector) => document.querySelector(selector);
const esc = (v) =>
  String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const digits = (s) => (lang === "fa" ? String(s).replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[d]) : String(s));
const formatTime = (s) => {
  const m = Math.floor(s / 60);
  const x = Math.round(s % 60).toString().padStart(2, "0");
  return digits(`${m}:${x}`);
};
const haptic = (kind = "light") => tg?.HapticFeedback?.impactOccurred?.(kind);
let statusTimer = null;
const status = (text) => {
  $("#status").textContent = text;
  clearTimeout(statusTimer);
  if (text) statusTimer = setTimeout(() => ($("#status").textContent = ""), 4000);
};

// Tracks grouped for the combo boxes: one group per folder in audio/.
let groups = [];
// Colour index (g0-g5 in app.css); folders beyond six reuse the colours.
const groupOf = (name) => Math.max(0, groups.indexOf(tracks.find((x) => x.name === name)?.group)) % 6;

function trackOptions(selected = "", noneLabel = null) {
  let html = noneLabel === null ? "" : `<option value="">${esc(noneLabel)}</option>`;
  groups.forEach((name) => {
    const group = tracks.filter((x) => x.group === name);
    if (!group.length) return;
    html +=
      `<optgroup label="${esc(groupLabel(name))}">` +
      group
        .map(
          (x) =>
            `<option value="${esc(x.name)}"${x.name === selected ? " selected" : ""}>${esc(titleOf(x.name))} (${formatTime(x.duration)})</option>`,
        )
        .join("") +
      `</optgroup>`;
  });
  return html;
}

// ---------------------------------------------------------------- previews

const player = new Audio();
let playingButton = null;
function stopPreview() {
  player.pause();
  if (playingButton) playingButton.textContent = "▶";
  playingButton = null;
}
player.addEventListener("ended", stopPreview);
function togglePreview(name, button) {
  if (playingButton === button) return stopPreview();
  stopPreview();
  if (!name) return status(t("nothingToPreview"));
  status("");
  player.src = "./previews/" + name.split("/").map(encodeURIComponent).join("/");
  player.play().catch((error) => {
    // Pressing another ▶ quickly interrupts this one: that is not a failure.
    if (error?.name !== "AbortError") status(t("previewFailed"));
    if (playingButton === button) stopPreview();
  });
  playingButton = button;
  button.textContent = "■";
  haptic();
}
document.addEventListener("click", (e) => {
  const button = e.target.closest("[data-preview-for]");
  if (button) togglePreview($("#" + button.dataset.previewFor).value, button);
  const bgButton = e.target.closest("[data-preview-bg]");
  if (bgButton) togglePreview(sequence[Number(bgButton.dataset.previewBg)]?.bg?.name, bgButton);
  const mainButton = e.target.closest("[data-preview-main]");
  if (mainButton) togglePreview(sequence[Number(mainButton.dataset.previewMain)]?.name, mainButton);
});

// ---------------------------------------------------------------- rendering

function applyLanguage() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "fa" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n)));
  $("#langToggle").textContent = t("langButton");
  localStorage.setItem("lang", lang);
  if (tracks.length) renderAll();
}
$("#langToggle").addEventListener("click", () => {
  lang = lang === "fa" ? "en" : "fa";
  haptic();
  applyLanguage();
});

function renderAll() {
  renderPresets();
  renderPickers();
  renderTimeline();
}

function renderPresets() {
  $("#presets").innerHTML = PRESETS.map((preset, i) => {
    const total = preset.portions.reduce((s, p) => s + (tracks.find((x) => x.name === p.name)?.duration ?? 0), 0);
    return `<button type="button" class="preset" data-preset="${i}"><span class="preset-icon">${preset.icon}</span><span class="preset-body"><strong>${esc(preset.title[lang])}</strong><small>${esc(preset.desc[lang])}</small></span><span class="preset-meta">${digits(Math.round(total / 60))} ${t("min")}<br>${digits(preset.portions.length)} ${t("portions")}</span></button>`;
  }).join("");
  document.querySelectorAll("[data-preset]").forEach((b) =>
    b.addEventListener("click", () => loadPreset(PRESETS[Number(b.dataset.preset)])),
  );
}

function loadPreset(preset) {
  sequence = preset.portions
    .map(({ name, bg, volume }) => {
      const x = tracks.find((track) => track.name === name);
      return x && { ...x, start: 0, end: x.duration, volume: volume ?? 100, bg: bg ? { ...bg } : null };
    })
    .filter(Boolean);
  $("#fade").value = "0";
  haptic("medium");
  renderTimeline();
  $("#timeline").scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderPickers() {
  const keepMain = $("#mainTrack").value, keepAdd = $("#addBg").value, keepWhole = $("#bgTrack").value;
  $("#mainTrack").innerHTML = trackOptions(keepMain, t("chooseMain"));
  $("#addBg").innerHTML = trackOptions(keepAdd, t("noBackground"));
  $("#bgTrack").innerHTML = trackOptions(keepWhole, t("none"));
}

$("#addPortion").addEventListener("click", () => {
  const main = $("#mainTrack"), bg = $("#addBg");
  if (!main.value) return status(t("chooseMainFirst"));
  if (sequence.length >= 8) return status(t("full"));
  status("");
  const x = tracks.find((track) => track.name === main.value);
  if (!x) return;
  sequence.push({ ...x, start: 0, end: x.duration, volume: 100, bg: bg.value ? { name: bg.value, volume: 100, loop: true } : null });
  main.value = "";
  bg.value = "";
  haptic("medium");
  renderTimeline();
});

// The repeat option only matters, and is only shown, when the background is
// shorter than the portion; a longer background simply stops with the portion.
function repeatOption(x, i) {
  const bgLength = tracks.find((track) => track.name === x.bg.name)?.duration ?? 0;
  if (bgLength >= x.duration - 0.5) return "";
  const label = t("loopPortion").replace("{bg}", formatTime(bgLength)).replace("{main}", formatTime(x.duration));
  return `<label class="check"><input type="checkbox" data-bg-field="loop" data-index="${i}"${x.bg.loop ? " checked" : ""}> ${esc(label)}</label>`;
}

function portionHtml(x, i) {
  const bgControls = x.bg
    ? `<div class="control"><label>${t("bgVolume")} <span data-label="bgvolume-${i}">${digits(x.bg.volume)}%</span></label><input type="range" min="0" max="200" step="5" value="${x.bg.volume}" data-bg-field="volume" data-index="${i}"></div>${repeatOption(x, i)}`
    : "";
  return `<article class="timeline-item g${groupOf(x.name)}" data-index="${i}">
    <div class="item-head">
      <div><strong>${digits(i + 1)}. ${esc(titleOf(x.name))}</strong><small data-label="length-${i}">${formatTime(x.end - x.start)}${x.bg ? ` · ${t("with")} ${esc(titleOf(x.bg.name))}` : ""}</small></div>
      <div class="move">
        <button type="button" class="play" data-preview-main="${i}" aria-label="Preview">▶</button>
        <button type="button" data-move="${i}" data-dir="-1" aria-label="Up"${i === 0 ? " disabled" : ""}>↑</button>
        <button type="button" data-move="${i}" data-dir="1" aria-label="Down"${i === sequence.length - 1 ? " disabled" : ""}>↓</button>
      </div>
    </div>
    <div class="controls">
      <div class="control wide"><label>${t("volume")} <span data-label="volume-${i}">${digits(x.volume)}%</span></label><input type="range" min="0" max="200" step="5" value="${x.volume}" data-field="volume" data-index="${i}"></div>
      <div class="portion-bg"><label>${t("bgForPortion")}</label><div class="pick"><select data-bg-name data-index="${i}">${trackOptions(x.bg?.name ?? "", t("noBackground"))}</select>${x.bg ? `<button type="button" class="play" data-preview-bg="${i}" aria-label="Preview">▶</button>` : ""}</div>${bgControls}</div>
      <button type="button" class="remove" data-remove="${i}">${t("remove")}</button>
    </div>
  </article>`;
}

function setLabel(key, text) {
  const el = document.querySelector(`[data-label="${key}"]`);
  if (el) el.textContent = text;
}

function renderTimeline() {
  stopPreview();
  const timeline = $("#timeline");
  timeline.innerHTML = sequence.length
    ? sequence.map(portionHtml).join("")
    : `<article class="timeline-item empty"><small>${t("empty")}</small></article>`;

  // While dragging a slider only its label, the bar and the total change, so
  // sliders stay smooth on phones; the whole list is redrawn when released.
  timeline.querySelectorAll("[data-field]").forEach((input) => {
    input.addEventListener("input", () => {
      const i = Number(input.dataset.index), x = sequence[i], value = Number(input.value);
      if (input.dataset.field === "volume") x.volume = value;
      setLabel(`volume-${i}`, `${digits(x.volume)}%`);
      setLabel(`length-${i}`, formatTime(x.end - x.start) + (x.bg ? ` · ${t("with")} ${titleOf(x.bg.name)}` : ""));
      renderSummary();
    });
    input.addEventListener("change", renderTimeline);
  });
  timeline.querySelectorAll("[data-bg-name]").forEach((select) =>
    select.addEventListener("change", () => {
      const x = sequence[Number(select.dataset.index)];
      x.bg = select.value ? { name: select.value, volume: x.bg?.volume ?? 100, loop: x.bg?.loop ?? true } : null;
      haptic();
      renderTimeline();
    }),
  );
  timeline.querySelectorAll("[data-bg-field]").forEach((input) => {
    const i = Number(input.dataset.index);
    if (input.type === "checkbox") {
      input.addEventListener("change", () => (sequence[i].bg.loop = input.checked));
    } else {
      input.addEventListener("input", () => {
        sequence[i].bg.volume = Number(input.value);
        setLabel(`bgvolume-${i}`, `${digits(input.value)}%`);
      });
    }
  });
  timeline.querySelectorAll("[data-move]").forEach((b) =>
    b.addEventListener("click", () => {
      const i = Number(b.dataset.move), j = i + Number(b.dataset.dir);
      if (j < 0 || j >= sequence.length) return;
      [sequence[i], sequence[j]] = [sequence[j], sequence[i]];
      haptic();
      renderTimeline();
    }),
  );
  timeline.querySelectorAll("[data-remove]").forEach((b) =>
    b.addEventListener("click", () => {
      sequence.splice(Number(b.dataset.remove), 1);
      haptic("medium");
      renderTimeline();
    }),
  );
  renderSummary();
}

// Proportional bar of the timeline: portions on top, their backgrounds below.
function renderSummary() {
  const total = sequence.reduce((s, x) => s + Math.max(0, x.end - x.start), 0);
  $("#totalDuration").textContent = formatTime(total);
  const bar = $("#bar");
  bar.hidden = !sequence.length;
  if (!sequence.length || !total) return;
  const whole = $("#bgTrack").value;
  bar.innerHTML =
    `<div class="bar-row">` +
    sequence
      .map((x, i) => {
        const w = (100 * Math.max(0, x.end - x.start)) / total;
        return `<span class="seg g${groupOf(x.name)}" style="flex-basis:${w}%" title="${esc(titleOf(x.name))}">${w > 8 ? digits(i + 1) : ""}</span>`;
      })
      .join("") +
    `</div><div class="bar-row thin">` +
    sequence
      .map((x) => {
        const w = (100 * Math.max(0, x.end - x.start)) / total;
        return `<span class="seg ${x.bg ? "g" + groupOf(x.bg.name) : "off"}" style="flex-basis:${w}%" title="${x.bg ? esc(titleOf(x.bg.name)) : ""}"></span>`;
      })
      .join("") +
    `</div>` +
    (whole ? `<div class="bar-row thin"><span class="seg g${groupOf(whole)}" style="flex-basis:100%" title="${esc(titleOf(whole))}"></span></div>` : "");
}

// ---------------------------------------------------------------- whole-mix background

$("#bgTrack").addEventListener("change", (e) => {
  $("#bgOptions").hidden = !e.target.value;
  renderSummary();
});
$("#bgVolume").addEventListener("input", (e) => ($("#bgVolumeLabel").textContent = `${digits(e.target.value)}%`));
function backgroundSelection() {
  const name = $("#bgTrack").value;
  if (!name) return null;
  return { name, volume: Number($("#bgVolume").value), loop: $("#bgLoop").checked };
}

// ---------------------------------------------------------------- theme

// Follow Telegram's light or dark theme.
function applyTheme() {
  document.documentElement.classList.toggle("light", tg?.colorScheme === "light");
}
tg?.onEvent?.("themeChanged", applyTheme);
applyTheme();

// ---------------------------------------------------------------- done

function returnSelections() {
  if (!sequence.length) return status(t("addOne"));
  const payload = {
    action: "selections_ready",
    tracks: sequence.map(({ name, start, end, volume, bg }) => ({ name, start, end, volume, ...(bg ? { bg } : {}) })),
    fadeSeconds: Number($("#fade").value),
    background: backgroundSelection(),
    lang,
    tz: Intl.DateTimeFormat().resolvedOptions().timeZone || "",
  };
  // (Opened from a keyboard button, the Mini App has no initData, so only
  // check that Telegram's object exists.)
  if (tg?.sendData) {
    status(t("returning"));
    tg.HapticFeedback?.notificationOccurred?.("success");
    tg.sendData(JSON.stringify(payload));
    window.setTimeout(() => tg.close(), 250);
  } else {
    status(t("openInTelegram"));
  }
}
$("#create").addEventListener("click", returnSelections);
// The page's own Done button stays pinned at the bottom, so Telegram's extra
// bottom button is not needed.
tg?.MainButton?.hide();

async function loadTracks() {
  const response = await fetch("./audio-manifest.json");
  const manifest = await response.json();
  tracks = manifest.tracks;
  groups = manifest.groups || [...new Set(tracks.map((x) => x.group))];
  renderAll();
}
applyLanguage();
loadTracks();
