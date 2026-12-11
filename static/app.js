const tg = window.Telegram?.WebApp;
tg?.expand();

let tracks = [];
let sequence = [];

const formatTime = (seconds) => {
  const mins = Math.floor(seconds / 60);
  const secs = Math.round(seconds % 60)
    .toString()
    .padStart(2, "0");
  return `${mins}:${secs}`;
};

async function loadTracks() {
  const response = await fetch("/api/audio");
  const data = await response.json();
  tracks = data.tracks;
  renderLibrary();
}

function renderLibrary() {
  document.querySelector("#library").innerHTML = tracks
    .map(
      (track) => `
    <article class="track">
      <div><strong>${track.title}</strong><small>${formatTime(track.duration)}</small></div>
      <button type="button" data-add="${track.name}">＋ Add</button>
    </article>
  `,
    )
    .join("");

  document.querySelectorAll("[data-add]").forEach((button) => {
    button.addEventListener("click", () => addTrack(button.dataset.add));
  });
}

function addTrack(name) {
  if (sequence.length >= 8) return;
  const track = tracks.find((item) => item.name === name);
  if (!track) return;
  sequence.push({ ...track, start: 0, end: track.duration, volume: 100 });
  renderTimeline();
}

function renderTimeline() {
  const timeline = document.querySelector("#timeline");
  timeline.innerHTML = sequence.length
    ? sequence
        .map(
          (track, index) => `
      <article class="timeline-item" draggable="true" data-index="${index}">
        <strong>${index + 1}. ${track.title}</strong>
        <small>${formatTime(track.end - track.start)}</small>
        <div class="controls">
          <div class="control">
            <label>Start <span>${formatTime(track.start)}</span></label>
            <input type="range" min="0" max="${track.duration}" step="1" value="${track.start}" data-field="start" data-index="${index}">
          </div>
          <div class="control">
            <label>End <span>${formatTime(track.end)}</span></label>
            <input type="range" min="0" max="${track.duration}" step="1" value="${track.end}" data-field="end" data-index="${index}">
          </div>
          <div class="control">
            <label>Volume <span>${track.volume}%</span></label>
            <input type="range" min="0" max="200" step="5" value="${track.volume}" data-field="volume" data-index="${index}">
          </div>
          <button type="button" data-remove="${index}">Remove</button>
        </div>
      </article>
    `,
        )
        .join("")
    : `<article class="timeline-item"><small>No tracks in the timeline.</small></article>`;

  timeline.querySelectorAll("[data-field]").forEach((input) => {
    input.addEventListener("input", () => {
      const index = Number(input.dataset.index);
      const field = input.dataset.field;
      const value = Number(input.value);
      if (field === "start")
        sequence[index].start = Math.min(value, sequence[index].end);
      if (field === "end")
        sequence[index].end = Math.max(value, sequence[index].start);
      if (field === "volume") sequence[index].volume = value;
      renderTimeline();
    });
  });

  timeline.querySelectorAll("[data-remove]").forEach((button) => {
    button.addEventListener("click", () => {
      sequence.splice(Number(button.dataset.remove), 1);
      renderTimeline();
    });
  });

  timeline.querySelectorAll(".timeline-item").forEach((item) => {
    item.addEventListener("dragstart", () => item.classList.add("dragging"));
    item.addEventListener("dragend", () => item.classList.remove("dragging"));
    item.addEventListener("dragover", (event) => {
      event.preventDefault();
      const dragging = timeline.querySelector(".dragging");
      if (!dragging || dragging === item) return;
      const rect = item.getBoundingClientRect();
      const after = event.clientY > rect.top + rect.height / 2;
      timeline.insertBefore(dragging, after ? item.nextSibling : item);
    });
  });

  const total = sequence.reduce(
    (sum, track) => sum + Math.max(0, track.end - track.start),
    0,
  );
  document.querySelector("#totalDuration").textContent = formatTime(total);
}

document.querySelector("#timeline").addEventListener("drop", () => {
  const items = [...document.querySelectorAll(".timeline-item[data-index]")];
  sequence = items.map((item) => sequence[Number(item.dataset.index)]);
  renderTimeline();
});

document.querySelector("#create").addEventListener("click", async () => {
  if (!sequence.length) {
    document.querySelector("#status").textContent = "Add at least one track.";
    return;
  }

  const button = document.querySelector("#create");
  button.disabled = true;
  document.querySelector("#status").textContent =
    "Creating and caching your mix...";

  try {
    const response = await fetch("/api/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tracks: sequence.map(({ name, start, end, volume }) => ({
          name,
          start,
          end,
          volume,
        })),
        fadeSeconds: Number(document.querySelector("#fade").value),
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not create mix");

    const downloadUrl = `/download/${result.filename}`;
    document.querySelector("#status").innerHTML =
      `<a href="${downloadUrl}" download>Download custom practice</a>`;
    tg?.sendData(
      JSON.stringify({
        action: "create",
        filename: result.filename,
        downloadUrl,
      }),
    );
  } catch (error) {
    document.querySelector("#status").textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

loadTracks();
