import json
import re
import time
from pathlib import Path
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup, NavigableString, Tag

import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://homeoint.org/books/boericmm/"
OUTPUT_FILE = "boericke_remedies.json"
FAILED_FILE = "failed_urls.txt"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def clean_text(text: str) -> str:
    """
    Clean extracted text.
    """
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def load_existing_data() -> list:
    """
    Load existing scraped data safely.
    """

    path = Path(OUTPUT_FILE)

    if not path.exists():
        return []

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    except json.JSONDecodeError:
        print("Broken JSON file detected. Starting fresh.")
        return []


def save_output(data: List[Dict]) -> None:
    """
    Save scraped data to JSON.
    """
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def log_failed_url(url: str) -> None:
    """
    Log failed URL.
    """
    with open(FAILED_FILE, "a", encoding="utf-8") as f:
        f.write(url + "\n")


def fetch_page(url: str):
    """
    Fetch and parse webpage.
    """

    try:

        response = requests.get(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 "
                    "(KHTML, like Gecko) "
                    "Chrome/124.0 Safari/537.36"
                )
            },
            timeout=30,
            verify=False
        )

        response.raise_for_status()

        return BeautifulSoup(
            response.text,
            "html.parser"
        )

    except Exception as e:

        print(f"FAILED URL: {url}")

        print(e)

        log_failed_url(url)

        return None


def fetch_letter_index(letter: str) -> Optional[BeautifulSoup]:
    """
    Fetch letter index page.
    """
    url = f"{BASE_URL}{letter.lower()}.htm"
    return fetch_page(url)


def parse_remedy_links(
    soup: BeautifulSoup,
    letter: str
) -> List[Dict[str, str]]:
    """
    Parse remedy links from letter page.
    """
    remedies = []

    for a in soup.find_all("a", href=True):

        href = a["href"]

        if href.endswith(".htm") and "/" in href:

            abbreviation = clean_text(a.get_text())

            remedies.append({
                "abbreviation": abbreviation,
                "url": BASE_URL + href,
                "letter": letter.upper()
            })

    return remedies


def extract_title_and_common_name(
    soup: BeautifulSoup
) -> (str, Optional[str]):
    """
    Extract full remedy name and common name.
    """

    title = ""

    common_name = None

    center = soup.find("center")

    if center:
        text = clean_text(center.get_text(" "))

        parts = re.split(r"\((.*?)\)", text)

        if parts:
            title = clean_text(parts[0])

        match = re.search(r"\((.*?)\)", text)

        if match:
            common_name = clean_text(match.group(1))

    return title, common_name


def scrape_remedy_page(
    url: str,
    abbreviation: str,
    letter: str
) -> Optional[Dict]:
    """
    Scrape remedy page.
    """

    soup = fetch_page(url)

    if not soup:
        return None

    full_name, common_name = extract_title_and_common_name(soup)

    body = soup.find("body")

    if not body:
        return None

    sections = {}
    relationships = None
    general_parts = []

    current_section = None

    for element in body.descendants:

        if isinstance(element, Tag):

            if element.name == "b":

                heading = clean_text(element.get_text())

                heading = heading.replace("--", "")
                heading = heading.replace(".", "")
                heading = heading.strip()

                if heading:

                    current_section = heading
                    sections[current_section] = ""

            continue

        if isinstance(element, NavigableString):

            text = clean_text(str(element))

            if not text:
                continue

            if current_section:

                sections[current_section] += " " + text

            else:
                general_parts.append(text)

    general = clean_text(" ".join(general_parts))

    # Clean sections
    cleaned_sections = {}

    for key, value in sections.items():

        value = clean_text(value)

        if value:
            cleaned_sections[key] = value

    # Extract relationships
    for key in list(cleaned_sections.keys()):

        if "relationship" in key.lower():
            relationships = cleaned_sections[key]

    remedy = {
        "abbreviation": abbreviation,
        "full_name": full_name,
        "common_name": common_name,
        "source_url": url,
        "letter": letter,
        "general": general,
        "sections": cleaned_sections,
        "relationships": relationships
    }

    return remedy


def main() -> None:
    """
    Main scraper workflow.
    """

    existing_data = load_existing_data()

    existing_urls = {
        item["source_url"]
        for item in existing_data
    }

    all_data = existing_data

    for letter in "abcdefghijklmnopqrstuvwxyz":

        soup = fetch_letter_index(letter)

        if not soup:
            continue

        remedies = parse_remedy_links(soup, letter)

        total = len(remedies)

        for idx, remedy in enumerate(remedies, start=1):

            url = remedy["url"]

            if url in existing_urls:
                continue

            data = scrape_remedy_page(
                url=url,
                abbreviation=remedy["abbreviation"],
                letter=remedy["letter"]
            )

            if data:

                all_data.append(data)

            if idx % 10 == 0:
                print(
                    f"[{letter.upper()}] "
                    f"Scraped {idx}/{total} remedies"
                    
                )

                save_output(all_data)

            time.sleep(0.7)

    print("Done.")


if __name__ == "__main__":
    main()