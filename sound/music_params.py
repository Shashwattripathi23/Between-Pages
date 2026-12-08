"""Mood -> musical parameters -> text prompt.

Input is one "block" from the Text Analyzer (see intent.md, data flow #3):
    {"blockId": "b1", "mood": "mysterious", "intensity": 0.4, "pacing": "slow",
     "setting": ["victorian", "indoors", "fireplace"], ...}

EDIT THE TABLES BELOW to change how the soundtrack sounds. Nothing else needs to change.
"""

# bpm = (min, max) range. Intensity (0-1) and pacing move the tempo inside that range.
MOOD_MAP = {
    "calm":        {"bpm": (50, 68),  "key": "C major", "instruments": ["soft piano", "warm pads"],
                    "texture": "sparse, long sustained notes, spacious reverb"},
    "mysterious":  {"bpm": (60, 80),  "key": "D minor", "instruments": ["cello", "piano", "low strings"],
                    "texture": "slow, restrained, unresolved harmony"},
    "tense":       {"bpm": (85, 118), "key": "A minor", "instruments": ["staccato strings", "low drone", "soft pulse"],
                    "texture": "pulsing, slowly rising, dissonant undertones"},
    "melancholic": {"bpm": (55, 72),  "key": "E minor", "instruments": ["solo piano", "violin"],
                    "texture": "slow, legato, gentle and wistful"},
    "joyful":      {"bpm": (95, 124), "key": "G major", "instruments": ["acoustic guitar", "light percussion", "pizzicato strings"],
                    "texture": "bright, warm, gently rhythmic"},
    "eerie":       {"bpm": (48, 66),  "key": "D minor", "instruments": ["glass pads", "distant choir-less drone", "bowed metal"],
                    "texture": "cold, hollow, detuned, very sparse"},
}

# Words the Text Analyzer might produce -> one of the moods above.
ALIASES = {
    "suspenseful": "tense", "anxious": "tense", "dramatic": "tense", "angry": "tense", "action": "tense",
    "sad": "melancholic", "sorrowful": "melancholic", "nostalgic": "melancholic", "wistful": "melancholic",
    "happy": "joyful", "cheerful": "joyful", "playful": "joyful", "hopeful": "joyful", "romantic": "calm",
    "peaceful": "calm", "serene": "calm", "relaxed": "calm", "neutral": "calm",
    "mystery": "mysterious", "curious": "mysterious", "intriguing": "mysterious",
    "dark": "eerie", "scary": "eerie", "creepy": "eerie", "ominous": "eerie", "horror": "eerie",
}

# Setting cue (substring match) -> texture words added to the prompt.
SETTING_TEXTURES = {
    "rain": "soft rain ambience", "storm": "distant thunder rumble", "fire": "warm crackling fireplace",
    "forest": "gentle forest air", "sea": "slow ocean swell", "ocean": "slow ocean swell",
    "city": "faint distant city hum", "night": "dark nocturnal pads", "battle": "distant low war drums",
    "victorian": "chamber music feel", "medieval": "modal, lute-like colour", "space": "wide cold synth pads",
    "desert": "dry, open, sparse", "snow": "cold, quiet, glassy",
}

PACING_FACTOR = {"slow": 0.0, "medium": 0.5, "moderate": 0.5, "fast": 1.0}

MOODS = list(MOOD_MAP)


def normalize_mood(mood: str) -> str:
    mood = (mood or "").strip().lower()
    if mood in MOOD_MAP:
        return mood
    return ALIASES.get(mood, "calm")


def build_params(block: dict) -> dict:
    """Return {"bpm", "key", "instruments", "energy", "mood"} for a block."""
    mood = normalize_mood(block.get("mood"))
    base = MOOD_MAP[mood]
    lo, hi = base["bpm"]
    intensity = min(1.0, max(0.0, float(block.get("intensity", 0.4))))
    pace = PACING_FACTOR.get(str(block.get("pacing", "medium")).lower(), 0.5)
    bpm = round(lo + (hi - lo) * (0.7 * intensity + 0.3 * pace))
    return {"mood": mood, "bpm": bpm, "key": base["key"],
            "instruments": list(base["instruments"]), "energy": round(intensity, 2)}


def build_prompt(block: dict, params: dict | None = None) -> str:
    """Text prompt for a music-generation model. Always instrumental, never vocals."""
    p = params or build_params(block)
    base = MOOD_MAP[p["mood"]]
    extras = []
    for cue in block.get("setting", []):
        for word, texture in SETTING_TEXTURES.items():
            if word in str(cue).lower() and texture not in extras:
                extras.append(texture)
    parts = [
        f"{block.get('pacing', 'slow')} {p['mood']} instrumental background music",
        ", ".join(p["instruments"]),
        p["key"],
        f"{p['bpm']} bpm",
        base["texture"],
    ] + extras[:2] + ["no vocals", "no sudden loud hits", "quiet, unobtrusive, suitable for reading", "seamless loop"]
    return ", ".join(parts)
