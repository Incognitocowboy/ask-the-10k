"""The data shapes passed between pipeline steps."""

from dataclasses import dataclass


@dataclass
class Filing:
    """One 10-K annual report on the SEC's site."""

    company: str  # ticker, e.g. "AAPL"
    cik: str  # SEC company ID, 10 digits with leading zeros
    fiscal_year: int
    accession: str  # SEC filing ID, e.g. "0000320193-25-000079"
    filed: str  # date filed, "YYYY-MM-DD"
    url: str  # link to the main HTML document


@dataclass
class Section:
    """One numbered part of a 10-K, such as "Item 1A. Risk Factors"."""

    item: str  # e.g. "Item 1A"
    title: str  # e.g. "Risk Factors"
    text: str
