import requests
from pathlib import Path
from os.path import isfile
from os import makedirs
import re

GUTENBERG_BASE_URL = "https://www.gutenberg.org/cache/epub"
DOWNLOAD_DIR = Path(__file__).resolve().parent.parent / "assets" / "books"
FIRST_CHAPTER_REGEX = r"^[^\S\r\n]{5,}((CHAPTER|Chapter)[^\S\r\n])?(?:I|1)[^\S\r\n]*$"
CHAPTERS_REGEX = r"^[^\S\r\n]{5,}((CHAPTER|Chapter)[^\S\r\n])?(?:(M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3}))|\d*)[.]?[^\S\r\n]*$"

def get_library_book(book_id: int):
    filepath = DOWNLOAD_DIR / f"{book_id}.txt"
    if isfile(filepath):
        with open(DOWNLOAD_DIR / f"{book_id}.txt", "r") as file:
            text = file.read()
        preprocessed_text = preprocess_book(text)
        return preprocessed_text
    return download_gutenberg(book_id)

def preprocess_book(text: str):
    # check for the first chapter heading
    if not re.search(FIRST_CHAPTER_REGEX, text, flags=re.MULTILINE):
        print("No first chapter heading detected.")
        return text
    # remove all text before first chapter heading
    matches = re.finditer(FIRST_CHAPTER_REGEX, text, flags=re.MULTILINE)
    for match in matches:
        text = text[match.end():]
    # remove all other chapter headings
    if not re.search(CHAPTERS_REGEX, text, flags=re.MULTILINE):
        print("No chapter headings detected.")
        return text
    for match in matches:
        text = text[:match.start()] + "\n" + text[match.end():]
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
    return preprocess_book(cleaned_text)

def download_gutenberg(gutenberg_id: int):
    filepath = DOWNLOAD_DIR / f"{gutenberg_id}.txt"
    url = f"{GUTENBERG_BASE_URL}/{gutenberg_id}/pg{gutenberg_id}.txt"
    response = requests.get(url)
    if response.status_code == 200:
        makedirs(DOWNLOAD_DIR, exist_ok=True)
        parsed_book = clean_gutenberg(response.content.decode("utf-8"))
        with open(filepath, "w") as file:
            file.write(parsed_book)
        return parsed_book
    print(f"Failed to download {url}")
    return ""

if __name__ == "__main__":
    get_library_book(64317)