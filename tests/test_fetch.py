import json
from pathlib import Path

import pytest

from ask10k import fetch
from ask10k.models import Filing

FIXTURE = Path(__file__).parent / "fixtures" / "submissions_sample.json"


@pytest.fixture
def submissions():
    return json.loads(FIXTURE.read_text())


def test_only_10k_forms(submissions):
    filings = fetch.parse_10k_filings(submissions, "AAPL")
    # 10-Q and 10-K/A rows must be skipped
    assert [f.accession for f in filings] == [
        "0000320193-25-000079",
        "0000320193-24-000123",
        "0000320193-23-000106",
    ]


def test_newest_first_and_limited_to_n(submissions):
    filings = fetch.parse_10k_filings(submissions, "AAPL", n=2)
    assert len(filings) == 2
    assert filings[0].filed > filings[1].filed


def test_fiscal_year_from_report_date(submissions):
    filings = fetch.parse_10k_filings(submissions, "AAPL")
    assert [f.fiscal_year for f in filings] == [2025, 2024, 2023]


def test_url_points_at_primary_document(submissions):
    first = fetch.parse_10k_filings(submissions, "AAPL")[0]
    assert first.url == (
        "https://www.sec.gov/Archives/edgar/data/320193/"
        "000032019325000079/aapl-20250927.htm"
    )
    assert first.company == "AAPL"
    assert first.cik == "0000320193"


def _filing():
    return Filing("AAPL", "0000320193", 2025, "0000320193-25-000079",
                  "2025-10-31", "https://example.com/doc.htm")


def test_download_saves_file(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "_get", lambda url: b"<html>report</html>")
    path = fetch.download_filing(_filing(), raw_dir=tmp_path)
    assert path == tmp_path / "AAPL_2025.html"
    assert path.read_bytes() == b"<html>report</html>"


def test_download_uses_cache(tmp_path, monkeypatch):
    (tmp_path / "AAPL_2025.html").write_text("already here")

    def no_network(url):
        raise AssertionError("should not download a cached filing")

    monkeypatch.setattr(fetch, "_get", no_network)
    path = fetch.download_filing(_filing(), raw_dir=tmp_path)
    assert path.read_text() == "already here"
