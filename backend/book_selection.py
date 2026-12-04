"""Module 2 - Book Selection (stub). Books come only from the built-in library."""

LIBRARY = [
    {"id": "lib_001", "title": "The Hound of the Baskervilles", "author": "Arthur Conan Doyle"},
    {"id": "lib_002", "title": "Pride and Prejudice", "author": "Jane Austen"},
    {"id": "lib_003", "title": "Frankenstein", "author": "Mary Shelley"},
]


def load_document(book_id: str) -> dict:
    # TODO: load the book's text, clean it, split into segments
    book = next(b for b in LIBRARY if b["id"] == book_id)
    segments = [
        {"segmentId": f"s{i + 1}", "index": i,
         "text": f"Dummy paragraph {i + 1}. " * 20, "wordCount": 60}
        for i in range(6)
    ]
    return {
        "docId": book_id,
        "title": book["title"],
        "author": book["author"],
        "source": "library",
        "totalWords": sum(s["wordCount"] for s in segments),
        "segments": segments,
    }
