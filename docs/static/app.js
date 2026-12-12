const tg = window.Telegram?.WebApp;
tg?.expand();
let tracks = [];
let sequence = [];
const formatTime = (s) => {
  const m = Math.floor(s / 60);
  const x = Math.round(s % 60)
    .toString()
    .padStart(2, "0");
  return `${m}:${x}`;
};
const esc = (v) =>
  String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// The full meditation as portions, each with the background it has in the
// finished version (volumes match its levels). Every portion stays editable.
const FULL_MEDITATION = [
  { name: "Sleep 1 - Relaxation and Supplication.mp3" },
  {
    name: "Astral 2 - Ham-Sah (short).mp3",
    bg: { name: "Prayers/Lord's Prayer (Abwoon D'bashmaya).mp3", volume: 10, loop: false },
  },
  { name: "Astral 3 - Deepening.mp3", bg: { name: "Crickets.mp3", volume: 15, loop: true } },
  { name: "Astral 4 - Exit 1 (rise, pull finger).mp3", bg: { name: "Crickets.mp3", volume: 15, loop: true } },
  { name: "Astral 5 - Exit 2.mp3", bg: { name: "Crickets.mp3", volume: 15, loop: true } },
  { name: "Astral 6 - Exit 3.mp3", bg: { name: "Crickets.mp3", volume: 15, loop: true } },
];
function loadFullMeditation() {
  sequence = FULL_MEDITATION.map(({ name, bg }) => {
    const t = tracks.find((x) => x.name === name);
    return t && { ...t, start: 0, end: t.duration, volume: 100, bg: bg ? { ...bg } : null };
  }).filter(Boolean);
  document.querySelector("#fade").value = "0";
  renderTimeline();
  document.querySelector("#timeline").scrollIntoView({ behavior: "smooth" });
}
document.querySelector("#loadFull").addEventListener("click", loadFullMeditation);
function backgroundControls(t, i) {
  const options = trackOptions(t.bg?.name ?? "", "No background");
  const settings = t.bg
    ? `<div class="control"><label>Background volume <span>${t.bg.volume}%</span></label><input type="range" min="0" max="200" step="5" value="${t.bg.volume}" data-bg-field="volume" data-index="${i}"></div><label class="check"><input type="checkbox" data-bg-field="loop" data-index="${i}"${t.bg.loop ? " checked" : ""}> Loop under this portion</label>`
    : "";
  return `<div class="portion-bg"><label>Background for this portion</label><select data-bg-name data-index="${i}">${options}</select>${settings}</div>`;
}
async function loadTracks() {
  const r = await fetch("./audio-manifest.json");
  const d = await r.json();
  tracks = d.tracks;
  renderLibrary();
  renderBackgroundOptions();
}
function renderBackgroundOptions() {
  const select = document.querySelector("#bgTrack");
  select.innerHTML = trackOptions("", "None");
}
document.querySelector("#bgTrack").addEventListener("change", (e) => {
  document.querySelector("#bgOptions").hidden = !e.target.value;
});
document.querySelector("#bgVolume").addEventListener("input", (e) => {
  document.querySelector("#bgVolumeLabel").textContent = `${e.target.value}%`;
});
function backgroundSelection() {
  const name = document.querySelector("#bgTrack").value;
  if (!name) return null;
  return {
    name,
    volume: Number(document.querySelector("#bgVolume").value),
    loop: document.querySelector("#bgLoop").checked,
  };
}
// Tracks grouped for the combo boxes.
const GROUPS = [
  ["Meditation portions", (t) => /^(Sleep|Astral) /.test(t.name)],
  ["Imagination", (t) => t.name.startsWith("Imagination")],
  ["Prayers", (t) => t.name.startsWith("Prayers/")],
  ["Mantras and sounds", () => true],
];
function trackOptions(selected = "", noneLabel = null) {
  const left = [...tracks];
  let html = noneLabel === null ? "" : `<option value="">${esc(noneLabel)}</option>`;
  for (const [label, test] of GROUPS) {
    const group = left.filter(test);
    group.forEach((t) => left.splice(left.indexOf(t), 1));
    if (!group.length) continue;
    html +=
      `<optgroup label="${esc(label)}">` +
      group
        .map(
          (t) =>
            `<option value="${esc(t.name)}"${t.name === selected ? " selected" : ""}>${esc(t.title)} (${formatTime(t.duration)})</option>`,
        )
        .join("") +
      `</optgroup>`;
  }
  return html;
}
function renderLibrary() {
  document.querySelector("#mainTrack").innerHTML = trackOptions("", "Choose the main audio…");
  document.querySelector("#addBg").innerHTML = trackOptions("", "No background");
}
document.querySelector("#addPortion").addEventListener("click", () => {
  const main = document.querySelector("#mainTrack");
  const bg = document.querySelector("#addBg");
  if (!main.value) {
    document.querySelector("#status").textContent = "Choose the main audio first.";
    return;
  }
  if (sequence.length >= 8) {
    document.querySelector("#status").textContent = "The timeline holds up to 8 portions.";
    return;
  }
  document.querySelector("#status").textContent = "";
  addTrack(main.value, bg.value ? { name: bg.value, volume: 40, loop: true } : null);
  main.value = "";
  bg.value = "";
});
function addTrack(name, bg = null) {
  if (sequence.length >= 8) return;
  const t = tracks.find((x) => x.name === name);
  if (!t) return;
  sequence.push({ ...t, start: 0, end: t.duration, volume: 100, bg });
  renderTimeline();
}
function renderTimeline() {
  const timeline = document.querySelector("#timeline");
  timeline.innerHTML = sequence.length
    ? sequence
        .map(
          (t, i) =>
            `<article class="timeline-item" draggable="true" data-index="${i}"><strong>${i + 1}. ${esc(t.title)}</strong><small>${formatTime(t.end - t.start)}${t.bg ? ` · with ${esc(tracks.find((x) => x.name === t.bg.name)?.title ?? t.bg.name)}` : ""}</small><div class="controls"><div class="control"><label>Start <span>${formatTime(t.start)}</span></label><input type="range" min="0" max="${t.duration}" step="1" value="${t.start}" data-field="start" data-index="${i}"></div><div class="control"><label>End <span>${formatTime(t.end)}</span></label><input type="range" min="0" max="${t.duration}" step="1" value="${t.end}" data-field="end" data-index="${i}"></div><div class="control"><label>Volume <span>${t.volume}%</span></label><input type="range" min="0" max="200" step="5" value="${t.volume}" data-field="volume" data-index="${i}"></div>${backgroundControls(t, i)}<button type="button" data-remove="${i}">Remove</button></div></article>`,
        )
        .join("")
    : `<article class="timeline-item"><small>No tracks in the timeline.</small></article>`;
  timeline.querySelectorAll("[data-field]").forEach((input) =>
    input.addEventListener("input", () => {
      const i = Number(input.dataset.index),
        field = input.dataset.field,
        value = Number(input.value);
      if (field === "start")
        sequence[i].start = Math.min(value, sequence[i].end);
      if (field === "end") sequence[i].end = Math.max(value, sequence[i].start);
      if (field === "volume") sequence[i].volume = value;
      renderTimeline();
    }),
  );
  timeline.querySelectorAll("[data-bg-name]").forEach((select) =>
    select.addEventListener("change", () => {
      const t = sequence[Number(select.dataset.index)];
      t.bg = select.value ? { name: select.value, volume: t.bg?.volume ?? 40, loop: t.bg?.loop ?? true } : null;
      renderTimeline();
    }),
  );
  timeline.querySelectorAll("[data-bg-field]").forEach((input) =>
    input.addEventListener(input.type === "checkbox" ? "change" : "input", () => {
      const t = sequence[Number(input.dataset.index)];
      if (input.dataset.bgField === "volume") t.bg.volume = Number(input.value);
      if (input.dataset.bgField === "loop") t.bg.loop = input.checked;
      renderTimeline();
    }),
  );
  timeline.querySelectorAll("[data-remove]").forEach((b) =>
    b.addEventListener("click", () => {
      sequence.splice(Number(b.dataset.remove), 1);
      renderTimeline();
    }),
  );
  timeline.querySelectorAll(".timeline-item").forEach((item) => {
    item.addEventListener("dragstart", () => item.classList.add("dragging"));
    item.addEventListener("dragend", () => item.classList.remove("dragging"));
    item.addEventListener("dragover", (e) => {
      e.preventDefault();
      const dragging = timeline.querySelector(".dragging");
      if (!dragging || dragging === item) return;
      const rect = item.getBoundingClientRect(),
        after = e.clientY > rect.top + rect.height / 2;
      timeline.insertBefore(dragging, after ? item.nextSibling : item);
    });
  });
  const total = sequence.reduce((s, t) => s + Math.max(0, t.end - t.start), 0);
  document.querySelector("#totalDuration").textContent = formatTime(total);
}
document.querySelector("#timeline").addEventListener("drop", () => {
  const items = [...document.querySelectorAll(".timeline-item[data-index]")];
  sequence = items.map((item) => sequence[Number(item.dataset.index)]);
  renderTimeline();
});
function returnSelections() {
  if (!sequence.length) {
    document.querySelector("#status").textContent = "Add at least one track.";
    return;
  }
  const payload = {
    action: "selections_ready",
    tracks: sequence.map(({ name, start, end, volume, bg }) => ({
      name,
      start,
      end,
      volume,
      ...(bg ? { bg } : {}),
    })),
    fadeSeconds: Number(document.querySelector("#fade").value),
    background: backgroundSelection(),
  };
  if (tg) {
    document.querySelector("#status").textContent =
      "Returning selections to Telegram...";
    tg.sendData(JSON.stringify(payload));
    window.setTimeout(() => tg.close(), 250);
  } else {
    document.querySelector("#status").textContent =
      "Open this page inside Telegram to return your selections.";
  }
}
document.querySelector("#create").addEventListener("click", returnSelections);
// The page's own Done button stays pinned at the bottom, so Telegram's extra
// bottom button is not needed.
tg?.MainButton?.hide();
loadTracks();
