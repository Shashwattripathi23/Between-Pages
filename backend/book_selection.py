"""Module 2 - Book Selection (stub). Books come only from the built-in library."""
from get_book_text import get_library_book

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
     "year": 1897, "note": "Vampires · Horror · Count Dracula"},
    {"id": 98, "title": "A Tale of Two Cities", "author": "Charles Dickens",
     "year": 1859, "note": "France · War · Lookalikes"}
]

EMPTY_BOOK = {"id": 0, "title": "Unknown title", "author": "Unknown author", "year": 0, "note": "No note"}

def parse_passages(text: str):
    passages = text.split("\n\n")
    return [passage.split("\n") for passage in passages]

def load_document(book_id: str) -> dict:
    book = next((b for b in LIBRARY if b["id"] == book_id), EMPTY_BOOK)
    if book["id"] == 0:
        return {
            "docId": book_id,
            "title": "Unknown title",
            "author": "Unknown author",
            "source": "library",
            "totalWords": 0,
            "segments": [],
        }
    # download book text if necessary
    book_text = get_library_book(book_id)
    segments = []
    passages = parse_passages(book_text)
    for i in range(10):
        segments.append({"segmentId": f"s{i + 1}", "index": i,
                         "text": passages[i], "wordCount": len(book_text.split("\n"))})
    return {
        "docId": book_id,
        "title": book["title"],
        "author": book["author"],
        "source": "library",
        "totalWords": sum(s["wordCount"] for s in segments),
        "segments": segments,
    }

if __name__ == "__main__":
    print(load_document(64317))
