import requests
from pathlib import Path
from os.path import isfile, isdir
from os import makedirs, listdir
import re

GUTENBERG_BASE_URL = "https://www.gutenberg.org/cache/epub"
DOWNLOAD_DIR = Path(__file__).resolve().parent.parent / "assets" / "books"

def get_library_book(book_id: int):
    book_dirpath = DOWNLOAD_DIR / f"{book_id}"
    book = []
    if isdir(book_dirpath):
        for file in chapter_files(book_id):
            with open(file, "r", encoding="utf-8") as f:
                text = f.read()
            book.append(preprocess_text(text))
        return book
    print(f"Please download the book with book_id={book_id} first.")
    return book

def chapter_files(book_id: int) -> list[Path]:
    """The book's chapter files in reading order (<id>-1.txt, <id>-2.txt, ... <id>-10.txt).
    Sorted by number, not by name: a plain sort would put chapter 10 straight after chapter 1."""
    pattern = re.compile(rf"^{book_id}-(\d+)\.txt$")
    numbered = [(int(m.group(1)), name) for name in listdir(DOWNLOAD_DIR / str(book_id))
                if (m := pattern.match(name))]
    return [DOWNLOAD_DIR / str(book_id) / name for _, name in sorted(numbered)]


def preprocess_text(text: str):
    text = text.replace("*", "").replace("_", " ")
    return text

def clean_gutenberg(text: str):
    text = re.sub(r"-{2,}", "", text)
    split_text = text.split("\n")
    # *** is used to denote the start and end of the gutenberg books
    indices = [i for i, sentence in enumerate(split_text) if "***" in sentence]
    clean_lines = split_text[indices[0]+1:indices[-1]-1]
    # clean trailing empty lines
    while not clean_lines[-1].strip():
        clean_lines = clean_lines[:-1]
    cleaned_text = "\n".join(clean_lines).replace("\r", "")
    return cleaned_text

def download_gutenberg(gutenberg_id: int):
    filepath = DOWNLOAD_DIR / f"{gutenberg_id}" / f"{gutenberg_id}.txt"
    if isfile(DOWNLOAD_DIR / f"{gutenberg_id}" / f"{gutenberg_id}-1.txt") or isfile(filepath):
        print(f"File (book ID={gutenberg_id}) is already present and parsed.")
        return ""
    if isfile(filepath):
        print(f"Please parse the book with ID={gutenberg_id}.")
        return ""
    url = f"{GUTENBERG_BASE_URL}/{gutenberg_id}/pg{gutenberg_id}.txt"
    response = requests.get(url)
    if response.status_code == 200:
        makedirs(DOWNLOAD_DIR, exist_ok=True)
        parsed_book = clean_gutenberg(response.content.decode("utf-8"))
        with open(filepath, "w", encoding="utf-8") as file:
            file.write(parsed_book)
        return parsed_book
    print(f"Failed to download {url}")
    return ""

if __name__ == "__main__":
    download_gutenberg(64317)