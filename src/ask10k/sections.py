"""Turn a 10-K's HTML into clean text, then split it into its numbered Items."""

import re
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from ask10k.models import Section

# The standard Items every 10-K uses (set by SEC rules). Using fixed titles
# means "RISK FACTORS", "Risk factors" and "Risk Factors" all come out the same.
ITEM_TITLES = {
    "1": "Business",
    "1A": "Risk Factors",
    "1B": "Unresolved Staff Comments",
    "1C": "Cybersecurity",
    "2": "Properties",
    "3": "Legal Proceedings",
    "4": "Mine Safety Disclosures",
    "5": "Market for Registrant's Common Equity, Related Stockholder Matters "
    "and Issuer Purchases of Equity Securities",
    "6": "[Reserved]",
    "7": "Management's Discussion and Analysis of Financial Condition "
    "and Results of Operations",
    "7A": "Quantitative and Qualitative Disclosures About Market Risk",
    "8": "Financial Statements and Supplementary Data",
    "9": "Changes in and Disagreements with Accountants on Accounting "
    "and Financial Disclosure",
    "9A": "Controls and Procedures",
    "9B": "Other Information",
    "9C": "Disclosure Regarding Foreign Jurisdictions that Prevent Inspections",
    "10": "Directors, Executive Officers and Corporate Governance",
    "11": "Executive Compensation",
    "12": "Security Ownership of Certain Beneficial Owners and Management "
    "and Related Stockholder Matters",
    "13": "Certain Relationships and Related Transactions, and Director Independence",
    "14": "Principal Accountant Fees and Services",
    "15": "Exhibit and Financial Statement Schedules",
    "16": "Form 10-K Summary",
}

# A heading is a line that starts with "Item 7." (any capitalization),
# optionally after "Part II" on the same line. The rest of the line must be short, so a
# sentence that happens to start with "Item 7 of this report..." is ignored.
HEADING = re.compile(
    r"^(?:part[ \t]+[iv]+[ \t]*[,.\-—–]?[ \t]*)?item[ \t]+(\d{1,2}[a-c]?)[ \t]*[.:\-—–]?[ \t]*(.{0,150})$",
    re.IGNORECASE | re.MULTILINE,
)

# Table-of-contents entries sit a few dozen characters apart. Real sections
# are thousands of characters long. Anything shorter than this is a TOC line.
MIN_SECTION_CHARS = 300

# 10-Ks are XHTML (HTML with embedded XBRL data); the HTML parser handles them fine.
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# Lines printed on every page that carry no content: "Table of Contents" links,
# page numbers, bare "PART II" / "Item 8" page headers, and footers like
# "Apple Inc. | 2026 Form 10-K | 59".
PAGE_FURNITURE = re.compile(
    r"^(table of contents"
    r"|\d{1,3}"
    r"|(part [ivx]+)?\s*(item \d{1,2}[a-c]?)?"
    r"|.{0,60}\| \d{4} form 10-k \| \d{1,3})$",
    re.IGNORECASE,
)

BLOCK_TAGS = ["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6"]


def _table_to_markdown(table):
    """Turn an HTML table into Markdown rows, cleaning up 10-K formatting."""
    rows = []
    for tr in table.find_all("tr"):
        raw = [" ".join(td.get_text(" ").split()) for td in tr.find_all(["td", "th"])]
        cells = []
        for position, cell in enumerate(raw):
            if not cell:
                if position == 0:
                    cells.append("")  # keep the label column so values line up
                continue  # 10-Ks use lots of empty cells for spacing
            if cells and cells[-1] in ("$", "("):
                cells[-1] += cell  # "$" + "416,161" -> "$416,161"
            elif cells and cell in ("%", ")", ")%"):
                cells[-1] += cell  # "6" + "%" -> "6%"
            else:
                cells.append(cell)
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""

    width = max(len(r) for r in rows)
    lines = []
    for i, row in enumerate(rows):
        row = row + [""] * (width - len(row))
        lines.append("| " + " | ".join(row) + " |")
        if i == 0:
            lines.append("|" + " --- |" * width)
    return "\n".join(lines)


def html_to_text(html):
    """Convert 10-K HTML to plain text, with tables as Markdown."""
    soup = BeautifulSoup(html, "lxml")

    # Drop things a reader never sees: scripts, styles, hidden XBRL data.
    for tag in soup.find_all(["script", "style"]):
        tag.decompose()
    for tag in soup.find_all(style=re.compile(r"display:\s*none", re.IGNORECASE)):
        tag.decompose()

    # Replace each table with its Markdown version, as its own paragraph.
    for table in soup.find_all("table"):
        table.replace_with("\n\n" + _table_to_markdown(table) + "\n\n")

    # Block elements end a line; inline <span>s don't (they're mid-sentence).
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for tag in soup.find_all(BLOCK_TAGS):
        tag.append("\n")

    text = soup.get_text().replace("\xa0", " ").replace("’", "'")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    text = "\n".join(line for line in lines if not PAGE_FURNITURE.match(line) or not line)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _is_heading(match):
    """A real heading names a known Item and has a title after it.

    This rules out page headers like "Item 1A" or "Item 1B, 1C" that some
    companies (Microsoft) print at the top of every page.
    """
    number, title = match.group(1).upper(), match.group(2)
    return number in ITEM_TITLES and (title[:1].isalpha() or title.startswith("["))


def split_sections(text):
    """Split clean 10-K text into Sections, skipping the table of contents."""
    candidates = [m for m in HEADING.finditer(text) if _is_heading(m)]

    # Pick the headings that start real sections. A table-of-contents line is
    # followed almost at once by the next heading. When an Item still shows up
    # more than once (e.g. the last TOC line is followed by a long intro), keep
    # the occurrence with the most text after it: that's the real section.
    def room_after(i):
        nxt = candidates[i + 1].start() if i + 1 < len(candidates) else len(text)
        return nxt - candidates[i].end()

    best = {}
    for i, match in enumerate(candidates):
        is_last = i + 1 == len(candidates)
        if not is_last and room_after(i) < MIN_SECTION_CHARS:
            continue  # a table-of-contents line, not a real section
        number = match.group(1).upper()
        if number not in best or room_after(i) > room_after(best[number]):
            best[number] = i
    starts = [candidates[i] for i in sorted(best.values())]

    # Each section runs until the next real heading.
    sections = []
    for i, match in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        number = match.group(1).upper()
        sections.append(
            Section(
                item=f"Item {number}",
                title=ITEM_TITLES[number],
                text=text[match.end() : end].strip(),
            )
        )
    return sections
