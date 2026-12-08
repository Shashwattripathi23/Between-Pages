"""Module 2 - Book Selection (stub). Books come only from the built-in library."""
from .get_book_text import get_library_book, download_gutenberg

LIBRARY = [
    {"id": 76, "title": "Adventures of Huckleberry Finn", "author": "Mark Twain",
     "year": 1884, "note": "Friendship · Adventure · Runaway children"},
    {"id": 64317, "title": "The Great Gatsby", "author": "F. Scott Fitzgerald",
     "year": 1925, "note": "First love · Rich people"},
    {"id": 1342, "title": "Pride and Prejudice", "author": "Jane Austen",
     "year": 1813, "note": "Young woman · Courtship · Sisters"},
    {"id": 84, "title": "Frankenstein; or, The Modern Prometheus", "author": "Mary Wollstonecraft Shelley",
     "year": 1818, "note": "Monsters · Scientist · Horror"},
    {"id": 11, "title": "Alice's Adventures in Wonderland", "author": "Lewis Carroll",
     "year": 1865, "note": "Fantasy · Children · Imaginary places"},
    {"id": 345, "title": "Dracula", "author": "Bram Stoker",
     "year": 1897, "note": "Vampires · Horror · Count Dracula"}
]

EMPTY_BOOK = {"id": 0, "title": "Unknown title", "author": "Unknown author", "year": 0, "note": "No note"}

ROMAN_NUMERALS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

def parse_passages(text: str):
    passages = text.split("\n\n")
    return [passage.split("\n") for passage in passages]

def get_book_selection(chapter: str):
    if chapter == 0:
        return "The whole book"
    if int(chapter) > len(ROMAN_NUMERALS):
        return "Unknown chapter"
    return f"Chapter {ROMAN_NUMERALS[int(chapter)-1]}"

def load_document(book_id: str) -> dict:
    book = next((b for b in LIBRARY if b["id"] == book_id), EMPTY_BOOK)
    if book["id"] == 0:
        return {
            "docId": book_id,
            "title": "Unknown title",
            "author": "Unknown author",
            "chapters": 0,
            "source": "library",
            "totalWords": 0,
            "segments": [],
        }
    # download book text if necessary
    book_text = get_library_book(book_id)
    chapter_segments = []
    segments = []
    total_words = 0
    for chapter_id, chapter in enumerate(book_text):
        passages = parse_passages(chapter)
        segments = []
        for segment_id, segment in enumerate(passages):
            segments.append({"segmentId": f"s{segment_id +1}", "chapter": chapter_id + 1,
                         "text": segment, "wordCount": len(" ".join(segment).split())})
        total_words += sum([s["wordCount"] for s in segments])
        chapter_segments.append(segments)
    
    return {
        "docId": book_id,
        "title": book["title"],
        "author": book["author"],
        "chapters": len(chapter_segments),
        "source": "library",
        "totalWords": total_words,
        "segments": chapter_segments,
    }

if __name__ == "__main__":
    for book in LIBRARY:
        download_gutenberg(book["id"])
