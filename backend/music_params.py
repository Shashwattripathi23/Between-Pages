"""Mood -> musical parameters -> text prompt (part of Module 4, Music Generator).

Input is one block from the Text Analyzer (intent.md, data flow #3):
    {"blockId": "b1", "mood": "mysterious", "intensity": 0.4, "pacing": "slow",
     "setting": "fireplace", ...}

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
    "eerie":       {"bpm": (48, 66),  "key": "D minor", "instruments": ["glass pads", "distant drone", "bowed metal"],
                    "texture": "cold, hollow, detuned, very sparse"},
}

# Words the Text Analyzer produces -> one of the moods above.
# backend/text_analyzer.py currently outputs: mysterious, tense, melancholic, calm,
# "forboding" (sic), inspiring, romantic, "optimisitic" (sic). Typos are kept on purpose.
ALIASES = {
    "forboding": "eerie", "foreboding": "eerie", "ominous": "eerie", "dark": "eerie",
    "scary": "eerie", "creepy": "eerie", "horror": "eerie",
    "inspiring": "joyful", "optimisitic": "joyful", "optimistic": "joyful", "happy": "joyful",
    "cheerful": "joyful", "playful": "joyful", "hopeful": "joyful",
    "romantic": "calm", "peaceful": "calm", "serene": "calm", "relaxed": "calm", "neutral": "calm",
    "suspenseful": "tense", "anxious": "tense", "dramatic": "tense", "angry": "tense", "action": "tense",
    "sad": "melancholic", "sorrowful": "melancholic", "nostalgic": "melancholic", "wistful": "melancholic",
    "mystery": "mysterious", "curious": "mysterious", "intriguing": "mysterious",
}

# Setting cue (substring match) -> texture words added to the prompt.
SETTING_TEXTURES = {
    "rain": "soft rain ambience", "storm": "distant thunder rumble", "fire": "warm crackling fireplace",
    "forest": "gentle forest air", "sea": "slow ocean swell", "ocean": "slow ocean swell",
    "city": "faint distant city hum", "night": "dark nocturnal pads", "battle": "distant low war drums",
    "victorian": "chamber music feel", "medieval": "modal, lute-like colour", "space": "wide cold synth pads",
    "desert": "dry, open, sparse", "snow": "cold, quiet, glassy", "castle": "stone-hall reverb",
    "ship": "slow ocean swell", "river": "gentle flowing water", "garden": "soft airy pads",
}

PACING_FACTOR = {"slow": 0.0, "medium": 0.5, "moderate": 0.5, "fast": 1.0}

MOODS = list(MOOD_MAP)


def normalize_mood(mood) -> str:
    mood = str(mood or "").strip().lower()
    if mood in MOOD_MAP:
        return mood
    return ALIASES.get(mood, "calm")          # unknown / "Unknown mood" -> calm


def _intensity(block: dict) -> float:
    try:
        value = float(block.get("intensity", 0.4))
    except (TypeError, ValueError):
        return 0.4
    if value < 0:                              # the analyzer uses -1.0 for "could not analyze"
        return 0.4
    return min(1.0, value)


def _settings(block: dict) -> list:
    """The analyzer gives ONE word (a string); the spec allows a list. Accept both."""
    setting = block.get("setting")
    if isinstance(setting, str):
        return [setting]
    if isinstance(setting, (list, tuple)):
        return [str(s) for s in setting]
    return []


def build_params(block: dict) -> dict:
    """Return {"mood", "bpm", "key", "instruments", "energy"} for a block."""
    mood = normalize_mood(block.get("mood"))
    base = MOOD_MAP[mood]
    lo, hi = base["bpm"]
    intensity = _intensity(block)
    pace = PACING_FACTOR.get(str(block.get("pacing", "medium")).lower(), 0.5)
    bpm = round(lo + (hi - lo) * (0.7 * intensity + 0.3 * pace))
    return {"mood": mood, "bpm": bpm, "key": base["key"],
            "instruments": list(base["instruments"]), "energy": round(intensity, 2)}


def build_prompt(block: dict, params: dict | None = None) -> str:
    """Text prompt for a music-generation model. Always instrumental, never vocals."""
    p = params or build_params(block)
    base = MOOD_MAP[p["mood"]]
    pacing = str(block.get("pacing", "slow")).lower()
    pacing = pacing if pacing in PACING_FACTOR else "slow"
    extras = []
    for cue in _settings(block):
        for word, texture in SETTING_TEXTURES.items():
            if word in cue.lower() and texture not in extras:
                extras.append(texture)
    parts = [
        f"{pacing} {p['mood']} instrumental background music",
        ", ".join(p["instruments"]),
        p["key"],
        f"{p['bpm']} bpm",
        base["texture"],
    ] + extras[:2] + ["no vocals", "no sudden loud hits", "quiet, unobtrusive, suitable for reading", "seamless loop"]
    return ", ".join(parts)
