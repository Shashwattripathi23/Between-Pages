"""Module 2 - Book Selection (stub). Books come only from the built-in library."""

LIBRARY = [
    {"id": "lib_001", "title": "The Hound of the Baskervilles", "author": "Arthur Conan Doyle",
     "year": 1902, "note": "Fog · moorland · a family curse"},
    {"id": "lib_002", "title": "Pride and Prejudice", "author": "Jane Austen",
     "year": 1813, "note": "Ballrooms · letters · slow-burning wit"},
    {"id": "lib_003", "title": "Frankenstein", "author": "Mary Shelley",
     "year": 1818, "note": "Ice · lightning · grief"},
    {"id": "lib_004", "title": "Dracula", "author": "Bram Stoker",
     "year": 1897, "note": "Castles · night trains · dread"},
    {"id": "lib_005", "title": "The Picture of Dorian Gray", "author": "Oscar Wilde",
     "year": 1890, "note": "Salons · candlelight · decay"},
]

_PLACEHOLDER = (
    "This is placeholder passage {n} of {title}. Once the library loader is built, the "
    "real text of the book will appear here, cleaned of headers and page numbers and "
    "split into passages like this one. Each passage carries its own word count, which "
    "the analyzer combines with your reading speed to estimate when the music should "
    "change. Until then, this paragraph stands in so the reading room has something to show."
)


def load_document(book_id: str) -> dict:
    # TODO: load the book's text, clean it, split into segments
    book = next(b for b in LIBRARY if b["id"] == book_id)
    segments = []
    for i in range(6):
        text = _PLACEHOLDER.format(n=i + 1, title=book["title"])
        segments.append({"segmentId": f"s{i + 1}", "index": i,
                         "text": text, "wordCount": len(text.split())})
    return {
        "docId": book_id,
        "title": book["title"],
        "author": book["author"],
        "source": "library",
        "totalWords": sum(s["wordCount"] for s in segments),
        "segments": segments,
    }
