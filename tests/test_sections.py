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
