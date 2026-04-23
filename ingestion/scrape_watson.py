import re
import requests
from bs4 import BeautifulSoup
from typing import List, Dict

URLS = [
    "https://www.binghamton.edu/watson/continuing-education/upcoming-courses.html",
    "https://www.binghamton.edu/watson/continuing-education/lean-six-sigma/",
    "https://www.binghamton.edu/watson/continuing-education/engineering-management/",
    "https://www.binghamton.edu/watson/continuing-education/engineering-professions/",
]


def clean_text(text: str) -> str:
    return " ".join(text.split()).strip()


def is_valid_chunk(text: str) -> bool:
    if not text or len(text.strip()) < 20:
        return False

    text_lower = text.lower().strip()

    bad_exact = {
        "newsletter",
        "questions?",
        "all courses",
        "news",
        "last updated",
        "https",
        "topics include",
        "who should attend",
        "research interests",
        "quality management fundamentals",
        "lean six sigma training",
        "about our lss training",
    }

    return text_lower not in bad_exact


def parse_course_line(line: str, page_title: str, url: str) -> Dict | None:
    line = clean_text(line)

    # only keep true course-like lines
    if not line.lower().startswith("lean"):
        return None

    if ":" in line:
        title_part, rest = line.split(":", 1)
    elif " - " in line:
        title_part, rest = line.split(" - ", 1)
    else:
        return None

    title_part = clean_text(title_part)
    rest = clean_text(rest)

    if len(title_part) < 3 or len(rest) < 3:
        return None

    # skip noisy non-course titles
    bad_titles = {
        "lean six sigma training",
        "customized course black belt",
        "lean and six sigma leader course",
        "lean fundamentals",
    }
    if title_part.lower() in bad_titles:
        return None

    registration_status = ""
    dates = ""
    delivery_mode = ""
    description = rest
    rest_lower = rest.lower()

    if "open year-round" in rest_lower or "open enrollment" in rest_lower:
        dates = "Open year-round"
        registration_status = "Open year-round"
        description = rest

    elif "offered twice a year" in rest_lower or "offered once a year" in rest_lower:
        dates = rest
        registration_status = "Not specified"
        description = rest

    else:
        match = re.search(r"\((.*?)\)", rest)
        if match:
            registration_status = clean_text(match.group(1))
            dates = clean_text(rest.replace(match.group(0), ""))
        else:
            dates = rest

    return {
        "title": title_part,
        "category": page_title,
        "dates": dates,
        "delivery_mode": delivery_mode,
        "registration_status": registration_status,
        "description": description,
        "source_url": url,
        "chunk_text": (
            f"Course: {title_part}. "
            f"Dates: {dates or 'Not specified'}. "
            f"Registration Status: {registration_status or 'Not specified'}. "
            f"Details: {description[:200]}."
        ),
    }


def parse_lean_six_sigma_courses(soup: BeautifulSoup, page_title: str, url: str) -> List[Dict]:
    """
    Special parser for the Lean Six Sigma page.
    We only want the actual COURSES list.
    """
    chunks = []

    text = soup.get_text("\n", strip=True)
    lines = [clean_text(x) for x in text.split("\n") if clean_text(x)]

    in_courses_section = False

    for line in lines:
        line_lower = line.lower()

        if line_lower == "courses":
            in_courses_section = True
            continue

        if not in_courses_section:
            continue

        # stop when page leaves the course listing area
        stop_markers = {
            "customized course black belt",
            "lean fundamentals",
            "topics include",
            "who should attend",
            "research interests",
            "last updated",
            "questions?",
        }
        if line_lower in stop_markers:
            break

        # keep only true Lean course rows
        course_chunk = parse_course_line(line, page_title, url)
        if course_chunk and is_valid_chunk(course_chunk["chunk_text"]):
            chunks.append(course_chunk)

    return chunks


def scrape_page(url: str) -> List[Dict]:
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    chunks = []

    title_tag = soup.find("h1")
    page_title = clean_text(title_tag.get_text()) if title_tag else "Watson Continuing Education"

    # Special handling for Lean Six Sigma page
    if "lean-six-sigma" in url:
        lean_chunks = parse_lean_six_sigma_courses(soup, page_title, url)
        if lean_chunks:
            return lean_chunks

    # Generic parser for other pages
    for tag in soup.find_all(["p", "li"]):
        text = clean_text(tag.get_text(" ", strip=True))
        if not text:
            continue

        split_lines = [clean_text(x) for x in re.split(r"\n|•", text) if clean_text(x)]

        for line in split_lines:
            course_chunk = parse_course_line(line, page_title, url)
            if course_chunk and is_valid_chunk(course_chunk["chunk_text"]):
                chunks.append(course_chunk)

    # limited fallback section chunks
    for heading in soup.find_all(["h2", "h3", "h4"]):
        heading_text = clean_text(heading.get_text())

        if heading_text.lower() in {
            "all courses",
            "last updated",
            "newsletter",
            "questions?",
            "topics include",
            "who should attend",
            "research interests",
            "quality management fundamentals",
            "courses",
        }:
            continue

        collected = []

        for sib in heading.find_next_siblings():
            if sib.name in ["h2", "h3", "h4"]:
                break

            text = clean_text(sib.get_text(" ", strip=True))
            if text and is_valid_chunk(text):
                collected.append(text)

        if collected:
            section_text = " ".join(collected)[:500]

            if is_valid_chunk(section_text):
                chunks.append({
                    "title": heading_text,
                    "category": page_title,
                    "dates": "",
                    "delivery_mode": "",
                    "registration_status": "",
                    "description": section_text[:200],
                    "source_url": url,
                    "chunk_text": f"Section: {heading_text}. {section_text}",
                })

    return chunks


def scrape_all() -> List[Dict]:
    all_chunks = []

    for url in URLS:
        try:
            all_chunks.extend(scrape_page(url))
        except Exception as e:
            print(f"Failed to scrape {url}: {e}")

    return all_chunks


if __name__ == "__main__":
    data = scrape_all()
    print(f"Scraped {len(data)} chunks")
    for item in data[:20]:
        print(item)