import hashlib
import json
import os
import subprocess

from flask import Flask, jsonify, render_template, request, send_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
CACHE_DIR = os.path.join(AUDIO_DIR, ".cache")
GENERATED_NAMES = {"custom-practice.mp3", "astral-practice.mp3", "fa-ra-on-with-crickets.mp3"}
MAX_TRACKS = 8
MAX_DURATION_MINUTES = 90

app = Flask(__name__)
os.makedirs(CACHE_DIR, exist_ok=True)


def audio_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Could not read duration")
    return float(result.stdout.strip())


def available_audio():
    if not os.path.isdir(AUDIO_DIR):
        return []

    items = []
    for name in sorted(os.listdir(AUDIO_DIR), key=str.lower):
        if not name.lower().endswith(".mp3") or name in GENERATED_NAMES:
            continue
        path = os.path.join(AUDIO_DIR, name)
        try:
            duration = audio_duration(path)
        except (RuntimeError, ValueError):
            duration = 0
        items.append({"name": name, "title": os.path.splitext(name)[0], "duration": round(duration, 3)})
    return items


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/audio")
def get_audio():
    return jsonify({"tracks": available_audio(), "maxTracks": MAX_TRACKS})


@app.post("/api/create")
def create_mix():
    payload = request.get_json(silent=True) or {}
    tracks = payload.get("tracks", [])
    fade_seconds = max(0, min(float(payload.get("fadeSeconds", 0)), 120))

    if not tracks:
        return jsonify({"error": "Add at least one track"}), 400
    if len(tracks) > MAX_TRACKS:
        return jsonify({"error": f"Maximum of {MAX_TRACKS} tracks"}), 400

    source_paths = []
    total_duration = 0
    normalized_tracks = []

    for track in tracks:
        name = os.path.basename(str(track.get("name", "")))
        if not name.lower().endswith(".mp3") or name in GENERATED_NAMES:
            return jsonify({"error": "Invalid audio track"}), 400

        path = os.path.join(AUDIO_DIR, name)
        if not os.path.isfile(path):
            return jsonify({"error": f"Missing track: {name}"}), 404

        source_duration = audio_duration(path)
        start = max(0, float(track.get("start", 0)))
        end = float(track.get("end", source_duration))
        end = min(max(start, end), source_duration)
        duration = end - start
        volume = max(0, min(float(track.get("volume", 100)), 200)) / 100

        if duration <= 0:
            return jsonify({"error": f"Invalid trim range: {name}"}), 400

        total_duration += duration
        if total_duration / 60 > MAX_DURATION_MINUTES:
            return jsonify({"error": f"Mix exceeds {MAX_DURATION_MINUTES} minutes"}), 400

        normalized_tracks.append({"name": name, "start": start, "duration": duration, "volume": volume})
        source_paths.append(path)

    cache_key = hashlib.sha256(json.dumps(normalized_tracks, sort_keys=True).encode() + f"|fade={fade_seconds}".encode()).hexdigest()[:16]
    output_name = f"mix-{cache_key}.mp3"
    output_path = os.path.join(CACHE_DIR, output_name)

    if os.path.isfile(output_path):
        return jsonify({"filename": output_name, "duration": round(total_duration, 3), "cached": True})

    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for path in source_paths:
        command.extend(["-i", path])

    filters = []
    for index, track in enumerate(normalized_tracks):
        filters.append(
            f"[{index}:a]atrim=start={track['start']:.3f}:duration={track['duration']:.3f},"
            f"asetpts=PTS-STARTPTS,volume={track['volume']:.3f}[a{index}]"
        )

    if fade_seconds <= 0:
        concat_inputs = "".join(f"[a{index}]" for index in range(len(normalized_tracks)))
        filters.append(f"{concat_inputs}concat=n={len(normalized_tracks)}:v=0:a=1[out]")
    elif len(normalized_tracks) == 1:
        filters.append("[a0]anull[out]")
    else:
        current_label = "a0"
        for index in range(1, len(normalized_tracks)):
            overlap = min(fade_seconds, normalized_tracks[index - 1]["duration"], normalized_tracks[index]["duration"])
            next_label = f"a{index}"
            output_label = "out" if index == len(normalized_tracks) - 1 else f"mix{index}"
            filters.append(
                f"[{current_label}][{next_label}]"
                f"acrossfade=d={overlap:.3f}:c1=tri:c2=tri[{output_label}]"
            )
            current_label = output_label

    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[out]",
        "-ac", "1", "-ar", "48000", "-codec:a", "libmp3lame", "-b:a", "32k",
        output_path,
    ])

    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        return jsonify({"error": result.stderr.strip() or "Could not create mix"}), 500

    return jsonify({"filename": output_name, "duration": round(total_duration, 3), "cached": False})


@app.get("/download/<filename>")
def download(filename):
    if not filename.startswith("mix-") or not filename.endswith(".mp3"):
        return jsonify({"error": "Invalid mix"}), 400
    path = os.path.join(CACHE_DIR, os.path.basename(filename))
    if not os.path.isfile(path):
        return jsonify({"error": "Mix not found"}), 404
    return send_file(path, as_attachment=True, download_name="custom-practice.mp3", mimetype="audio/mpeg")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("MINI_APP_PORT", "8080")), debug=False)
