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


@dataclass
class Chunk:
    """A small piece of a section: the unit we search over and cite."""

    id: str  # e.g. "NVDA-2026-1A-3"
    company: str
    fiscal_year: int
    item: str
    title: str
    url: str
    text: str  # starts with a header like "Nvidia — FY2026 — Item 1A. Risk Factors"
