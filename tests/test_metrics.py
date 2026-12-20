from ask10k.metrics import is_hit, recall_at_k, reciprocal_rank
from ask10k.models import Chunk


def chunk(company="NVDA", year=2026, item="Item 7", body="Some text."):
    return Chunk(f"{company}-{year}-x", company, year, item, "t", "u", f"Header\n\n{body}")


SECTION_Q = {"company": "NVDA", "fiscal_year": 2026, "items": ["Item 1A"]}
NUMBER_Q = {"company": "NVDA", "fiscal_year": 2026, "items": ["Item 7", "Item 15"],
            "answer": "18,497"}


def test_section_question_hit_needs_company_year_and_item():
    assert is_hit(chunk(item="Item 1A"), SECTION_Q)
    assert not is_hit(chunk(item="Item 7"), SECTION_Q)
    assert not is_hit(chunk(year=2025, item="Item 1A"), SECTION_Q)
    assert not is_hit(chunk(company="AAPL", item="Item 1A"), SECTION_Q)


def test_number_question_hit_needs_the_number_from_the_right_company():
    assert is_hit(chunk(body="| R&D | $18,497 | $12,914 |"), NUMBER_Q)
    # A later report repeats last year's number in its comparison column: still a hit.
    assert is_hit(chunk(year=2027, item="Item 15", body="| R&D | 20,000 | 18,497 |"), NUMBER_Q)
    assert not is_hit(chunk(body="| R&D | $12,914 |"), NUMBER_Q)
    assert not is_hit(chunk(company="AAPL", body="18,497"), NUMBER_Q)


def test_hit_at_position_three():
    results = [chunk(), chunk(), chunk(item="Item 1A"), chunk()]
    assert recall_at_k(results, SECTION_Q, 5) == 1.0
    assert recall_at_k(results, SECTION_Q, 1) == 0.0
    assert reciprocal_rank(results, SECTION_Q) == 1 / 3


def test_no_hit():
    results = [chunk(), chunk()]
    assert recall_at_k(results, SECTION_Q, 5) == 0.0
    assert reciprocal_rank(results, SECTION_Q) == 0.0


def test_keywords_narrow_a_big_section():
    question = dict(SECTION_Q, keywords=["export control", "China"])
    assert is_hit(chunk(item="Item 1A", body="New export controls limit sales to China."), question)
    assert not is_hit(chunk(item="Item 1A", body="Supply chain risks."), question)


def test_number_must_not_be_part_of_a_bigger_number():
    q = {"company": "NVDA", "fiscal_year": 2026, "items": ["Item 1"], "answer": "42,000"}
    assert is_hit(chunk(body="We had approximately 42,000 employees."), q)
    assert is_hit(chunk(body="| Employees | 42,000 |"), q)
    assert not is_hit(chunk(body="About 142,000 suppliers."), q)
    assert not is_hit(chunk(body="Total 42,000,000 shares."), q)
