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
async function loadTracks() {
  const r = await fetch("./audio-manifest.json");
  const d = await r.json();
  tracks = d.tracks;
  renderLibrary();
  renderBackgroundOptions();
}
function renderBackgroundOptions() {
  const select = document.querySelector("#bgTrack");
  select.innerHTML =
    `<option value="">None</option>` +
    tracks.map((t) => `<option value="${t.name}">${t.title}</option>`).join("");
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
function renderLibrary() {
  document.querySelector("#library").innerHTML = tracks
    .map(
      (t) =>
        `<article class="track"><div><strong>${t.title}</strong><small>${formatTime(t.duration)}</small></div><button type="button" data-add="${t.name}">＋ Add</button></article>`,
    )
    .join("");
  document
    .querySelectorAll("[data-add]")
    .forEach((b) => b.addEventListener("click", () => addTrack(b.dataset.add)));
}
function addTrack(name) {
  if (sequence.length >= 8) return;
  const t = tracks.find((x) => x.name === name);
  if (!t) return;
  sequence.push({ ...t, start: 0, end: t.duration, volume: 100 });
  renderTimeline();
}
function renderTimeline() {
  const timeline = document.querySelector("#timeline");
  timeline.innerHTML = sequence.length
    ? sequence
        .map(
          (t, i) =>
            `<article class="timeline-item" draggable="true" data-index="${i}"><strong>${i + 1}. ${t.title}</strong><small>${formatTime(t.end - t.start)}</small><div class="controls"><div class="control"><label>Start <span>${formatTime(t.start)}</span></label><input type="range" min="0" max="${t.duration}" step="1" value="${t.start}" data-field="start" data-index="${i}"></div><div class="control"><label>End <span>${formatTime(t.end)}</span></label><input type="range" min="0" max="${t.duration}" step="1" value="${t.end}" data-field="end" data-index="${i}"></div><div class="control"><label>Volume <span>${t.volume}%</span></label><input type="range" min="0" max="200" step="5" value="${t.volume}" data-field="volume" data-index="${i}"></div><button type="button" data-remove="${i}">Remove</button></div></article>`,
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
    tracks: sequence.map(({ name, start, end, volume }) => ({
      name,
      start,
      end,
      volume,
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
if (tg?.MainButton) {
  tg.MainButton.setText("Done - return to Telegram");
  tg.MainButton.onClick(returnSelections);
  tg.MainButton.show();
}
loadTracks();
