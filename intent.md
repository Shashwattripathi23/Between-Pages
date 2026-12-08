Between the pages: An interface where you can read books / Articles/ sections of books and have have music synced according to the content of the book played in the background.

UI Flow: 
Landing page ->
    Reading test ->
        Book / Article Selection ->
            Loading page (wait for music genration) ->
                Reading page +>

Modules:
1. Reading Test
2. Book Selection
3. Text Analyzer
4. Music Genrator
5. Sandbox

MODULE DESCRIPTIONS

1. Reading Test
Measures the user's reading speed before the session begins. The user presses Start, reads a short calibrated passage of known word count, and presses Stop; only that interval is timed. The passage is then hidden and the module asks two or three comprehension questions to confirm the passage was actually read. The output is the user's words-per-minute (WPM) score, which every later module uses to estimate how long the user spends on each part of the text so music changes land at the right moment.

2. Book Selection
Lets the user choose what to read: a book from the built-in library (public-domain Project Gutenberg titles), either the whole book or a single chapter. Books are downloaded and cleaned once (Gutenberg headers and footers stripped, split into chapter files in assets/books/); at runtime the module loads the chapter files and splits the content into ordered segments (paragraphs grouped into scenes or passages). It passes the cleaned, segmented text along with metadata such as title, author and total word count.

3. Text Analyzer
Reads each segment and works out its emotional and atmospheric character. For every segment it determines the dominant mood (e.g. tense, melancholic, joyful, calm), the intensity on a numeric scale, the pacing, and setting cues (e.g. rain, battle, city at night). The per-segment scoring (an emotion classifier plus pacing and setting heuristics) runs offline once per book and is saved in assets/parsed/; at runtime the module only loads those scores. It merges neighbouring segments into larger "music blocks", starting a new block only when the mood changes and the current block has lasted long enough, so the soundtrack does not change too often, and uses the WPM score from the Reading Test to give each block an estimated start time and duration.

4. Music Generator
Turns each music block's mood profile into audio. It maps the analyzer's attributes to musical parameters (tempo in BPM, key/mode, instrumentation, energy, genre) and builds a text prompt for each block, which it sends to a music generation model to produce a track lasting the block's estimated duration. It also creates short transitions so that one block's track fades smoothly into the next. This module runs while the Loading page is shown, generating the first blocks first so reading can start before the whole soundtrack is ready.

5. Sandbox
The reading environment where text and music come together. It displays the segmented text in a clean reader view and tracks the user's actual position through scroll position, the visible paragraph, and time on page. It plays the generated tracks, crossfading to the next block when the reader reaches its boundary rather than relying on estimated timing alone. It adjusts the user's effective WPM from observed behaviour, asks the Music Generator for upcoming blocks ahead of time, and gives playback controls (pause, volume, skip, regenerate track).

DATA FLOW

Reading Test ──► Book Selection ──► Text Analyzer ──► Music Generator ──► Sandbox
     │                                   ▲                                  │
     └──────────────── wpm ──────────────┘◄──── updated wpm / position ─────┘

1. Reading Test → Text Analyzer, Sandbox
JSON, stored in session state.
{
  "userId": "u_123",
  "wpm": 238,
  "comprehensionScore": 0.67,
  "testedAt": "2026-11-28T10:15:00Z"
}

2. Book Selection → Text Analyzer
JSON. Segments are ordered; wordCount per segment is needed for timing.
{
  "docId": "doc_001",
  "title": "The Hound of the Baskervilles",
  "author": "Arthur Conan Doyle",
  "source": "library",
  "totalWords": 5820,
  "segments": [
    { "segmentId": "s1", "index": 0, "text": "Mr. Sherlock Holmes, who was usually...", "wordCount": 312 },
    { "segmentId": "s2", "index": 1, "text": "...", "wordCount": 287 }
  ]
}

3. Text Analyzer → Music Generator
JSON. One object per music block; times are in seconds and come from wordCount / wpm * 60.
{
  "docId": "doc_001",
  "wpm": 238,
  "blocks": [
    {
      "blockId": "b1",
      "segmentIds": ["s1", "s2"],
      "mood": "mysterious",
      "intensity": 0.4,
      "pacing": "slow",
      "setting": ["victorian", "indoors", "fireplace"],
      "estStart": 0,
      "estDuration": 151
    }
  ]
}

4. Music Generator → Sandbox
JSON manifest that points to audio files (MP3/OGG, served by URL or as blob URLs). status lets the Sandbox start playback before all blocks are ready.
{
  "docId": "doc_001",
  "tracks": [
    {
      "blockId": "b1",
      "status": "ready | generating | failed",
      "audioUrl": "/audio/doc_001/b1.mp3",
      "duration": 151,
      "params": { "bpm": 72, "key": "D minor", "instruments": ["cello", "piano"], "energy": 0.4 },
      "prompt": "slow mysterious victorian chamber music, cello and piano, D minor, 72 bpm",
      "transitionOut": { "type": "crossfade", "ms": 3000 }
    }
  ]
}

5. Sandbox → Music Generator (feedback loop)
JSON events sent while reading, so upcoming blocks are generated and timed correctly.
{
  "docId": "doc_001",
  "event": "position_update | request_next | regenerate",
  "currentSegmentId": "s7",
  "currentBlockId": "b3",
  "observedWpm": 251,
  "timestamp": "2026-11-28T10:32:10Z"
}

