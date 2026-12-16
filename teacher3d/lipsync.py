"""
Audio-driven lip sync using Rhubarb Lip Sync (open source, offline).

Pipeline:
  voice.mp3 --ffmpeg--> voice.wav --rhubarb--> mouth_cues.json --Blender--> shape keys

Rhubarb mouth shapes: A (M/B/P closed), B (slightly open), C (E/I open),
D (wide open, AI), E (rounded O), F (W/U pucker), G (F/V), H (L/TH), X (rest).

Get Rhubarb: https://github.com/DanielSWolf/rhubarb-lip-sync/releases
Put the binary at ./tools/rhubarb (or set RHUBARB env var).
"""
import json
import os
import shutil
import subprocess

RHUBARB = os.environ.get("RHUBARB", "tools/rhubarb")

# Viseme -> shape key weights (0..1). Tuned for the procedural face shapes.
VISEME_WEIGHTS = {
    "A": {"Jaw_Open": 0.0, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.0},
    "B": {"Jaw_Open": 0.15, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.05},
    "C": {"Jaw_Open": 0.45, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.25},
    "D": {"Jaw_Open": 0.9, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.1},
    "E": {"Jaw_Open": 0.5, "Mouth_Pucker": 0.5, "Mouth_Wide": 0.0},
    "F": {"Jaw_Open": 0.2, "Mouth_Pucker": 0.7, "Mouth_Wide": 0.0},
    "G": {"Jaw_Open": 0.2, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.0},
    "H": {"Jaw_Open": 0.35, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.1},
    "X": {"Jaw_Open": 0.0, "Mouth_Pucker": 0.0, "Mouth_Wide": 0.0},
}


def to_wav(src, dst_wav):
    """Rhubarb needs WAV. Convert any audio file with ffmpeg."""
    subprocess.run(["ffmpeg", "-y", "-i", src, "-ac", "1", "-ar", "16000", dst_wav],
                   check=True, capture_output=True)
    return dst_wav


def run_rhubarb(wav_path, json_path):
    if not (os.path.exists(RHUBARB) or shutil.which(RHUBARB)):
        raise FileNotFoundError(f"Rhubarb not found at {RHUBARB}")
    subprocess.run([RHUBARB, "-f", "json", "--quiet", "-o", json_path, wav_path],
                   check=True)
    with open(json_path) as f:
        return json.load(f)["mouthCues"]


def cues_for(audio_path, workdir):
    os.makedirs(workdir, exist_ok=True)
    wav = os.path.join(workdir, "voice.wav")
    out = os.path.join(workdir, "mouth_cues.json")
    to_wav(audio_path, wav)
    return run_rhubarb(wav, out)


def apply_cues(mesh, cues, start_frame, fps=30, ramp_frames=2):
    """Keyframe the mouth shape keys from Rhubarb cues. Run inside Blender."""
    import bpy
    keys = mesh.data.shape_keys.key_blocks
    for name in ("Jaw_Open", "Mouth_Pucker", "Mouth_Wide"):
        if name not in keys:
            raise RuntimeError(f"Missing shape key {name}; run face_shapes.py first")
    for cue in cues:
        viseme = cue["value"]
        weights = VISEME_WEIGHTS.get(viseme, VISEME_WEIGHTS["X"])
        frame = start_frame + round(cue["start"] * fps)
        for name, w in weights.items():
            keys[name].value = w
            keys[name].keyframe_insert("value", frame=frame)
            keys[name].keyframe_insert("value", frame=frame + ramp_frames)
    print(f"Lip sync keyed: {len(cues)} mouth cues")


def add_audio_to_scene(audio_path, start_frame=1):
    """Put the voice track in the sequencer so it renders into the video."""
    import bpy
    scene = bpy.context.scene
    if scene.sequence_editor is None:
        scene.sequence_editor_create()
    scene.sequence_editor.sequences.new_sound(
        name="Voice", filepath=os.path.abspath(audio_path),
        channel=1, frame_start=start_frame)
