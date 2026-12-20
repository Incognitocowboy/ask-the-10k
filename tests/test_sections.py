from pathlib import Path

from ask10k.sections import html_to_text, split_sections

MINI = (Path(__file__).parent / "fixtures" / "mini_10k.html").read_text()


def test_table_becomes_markdown():
    text = html_to_text(MINI)
    assert "| Revenue | $416,161 | 6% |" in text
    assert "| Services | $109,158 | (14) |" in text


def test_spans_in_one_block_stay_on_one_line():
    text = html_to_text(MINI)
    assert "smartphones, personal computers and tablets." in text


def test_hidden_xbrl_header_removed():
    assert "hidden xbrl junk" not in html_to_text(MINI)


def test_non_breaking_spaces_normalized():
    text = html_to_text(MINI)
    assert "\xa0" not in text
    assert "Item 1. Business" in text


def test_split_sections_skips_table_of_contents():
    sections = split_sections(html_to_text(MINI))
    assert [s.item for s in sections] == ["Item 1", "Item 1A", "Item 7"]
    assert "smartphones" in sections[0].text
    assert "Risk Factors" not in sections[0].text  # TOC lines must not leak in


def test_section_titles_are_canonical():
    sections = split_sections(html_to_text(MINI))
    assert sections[1].title == "Risk Factors"
    assert sections[2].title == (
        "Management's Discussion and Analysis of Financial Condition "
        "and Results of Operations"
    )


def test_section_text_includes_its_table():
    item7 = split_sections(html_to_text(MINI))[2]
    assert "| Revenue |" in item7.text
    assert "higher iPhone sales" in item7.text


def test_running_page_headers_do_not_cut_sections():
    # Microsoft prints "Item 1A" at the top of every page of that section.
    filler = "Risk text. " * 40
    text = (
        f"Item 1A. Risk Factors\n\n{filler}\n\nItem 1A\n\nSecond page of risks. {filler}"
        f"\n\nItem 1B, 1C\n\nItem 7. Management's Discussion and Analysis\n\n{filler}"
    )
    sections = split_sections(text)
    assert [s.item for s in sections] == ["Item 1A", "Item 7"]
    assert "Second page of risks." in sections[0].text


def test_blank_label_cell_keeps_columns_aligned():
    html = (
        "<table><tr><td></td><td>2026</td><td></td><td>2025</td></tr>"
        "<tr><td>Revenue</td><td>$</td><td>10</td><td>$</td><td>8</td></tr></table>"
    )
    text = html_to_text(html)
    assert "| | 2026 | 2025 |" in text
    assert "| Revenue | $10 | $8 |" in text


def test_page_furniture_removed():
    html = (
        "<div>Revenue grew 6%.</div><div>Table of Contents</div><div>52</div>"
        "<div>PART II</div><div>Item 8</div><div>PART II Item 8</div>"
        "<div>Apple Inc. | 2026 Form 10-K | 59</div><div>Costs fell.</div>"
    )
    assert html_to_text(html) == "Revenue grew 6%.\nCosts fell."


def test_last_toc_line_before_long_intro_is_not_a_section():
    filler = "Forward-looking statements are discussed here. " * 20  # > 300 chars
    body = "Real business text. " * 100  # real sections are long
    text = (
        "Item 1. Business\nItem 1A. Risk Factors\nItem 7. Management's Discussion\n"
        f"{filler}\n"
        f"Item 1. Business\n{body}\nItem 1A. Risk Factors\n{body}\n"
        f"Item 7. Management's Discussion and Analysis\n{body}"
    )
    sections = split_sections(text)
    assert [s.item for s in sections] == ["Item 1", "Item 1A", "Item 7"]
    assert "Real business text." in sections[2].text
    assert "Forward-looking" not in " ".join(s.text for s in sections)
