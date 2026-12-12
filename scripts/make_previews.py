"""Make short listening previews for the Mini App's ▶ buttons.

For every track in docs/audio-manifest.json, writes a 20-second clip (leading
silence skipped, faded out) to docs/previews/<same name>, served by GitHub
Pages next to the Mini App. Clips already newer than their source are kept.

Run: .venv/bin/python scripts/make_previews.py
"""
import json
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
PREVIEW_DIR = os.path.join(BASE_DIR, "docs", "previews")
MANIFEST = os.path.join(BASE_DIR, "docs", "audio-manifest.json")
SECONDS = 20


def main() -> None:
    with open(MANIFEST, encoding="utf-8") as file:
        names = [track["name"] for track in json.load(file)["tracks"]]
    wanted = set()
    for name in names:
        source = os.path.join(AUDIO_DIR, name)
        target = os.path.join(PREVIEW_DIR, name)
        wanted.add(os.path.normpath(target))
        if os.path.isfile(target) and os.path.getmtime(target) >= os.path.getmtime(source):
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", source,
             "-af", f"silenceremove=start_periods=1:start_threshold=-45dB,atrim=duration={SECONDS},"
                    f"afade=t=in:d=0.5,afade=t=out:st={SECONDS - 3}:d=3",
             "-ac", "1", "-ar", "44100", "-codec:a", "libmp3lame", "-b:a", "64k", target],
            check=True,
        )
        print(f"preview: {name}")
    # Remove previews of tracks no longer in the manifest.
    for root, _, files in os.walk(PREVIEW_DIR):
        for filename in files:
            path = os.path.normpath(os.path.join(root, filename))
            if path not in wanted:
                os.remove(path)
                print(f"removed: {os.path.relpath(path, PREVIEW_DIR)}")


if __name__ == "__main__":
    main()
