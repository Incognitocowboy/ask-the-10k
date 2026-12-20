"""Find each company's recent 10-K filings on SEC EDGAR and download them."""

import json
import time
from pathlib import Path

import requests

from ask10k.config import COMPANIES, N_FILINGS, RAW_DIR, sec_user_agent
from ask10k.models import Filing

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{document}"

# The SEC allows at most 10 requests per second; stay well under it.
SECONDS_BETWEEN_REQUESTS = 0.2


def _get(url):
    """Download a URL politely and return its raw bytes."""
    time.sleep(SECONDS_BETWEEN_REQUESTS)
    response = requests.get(url, headers={"User-Agent": sec_user_agent()}, timeout=30)
    response.raise_for_status()
    return response.content


def parse_10k_filings(submissions, company, n=N_FILINGS):
    """Pick the n most recent 10-K filings out of EDGAR's submissions JSON."""
    recent = submissions["filings"]["recent"]
    cik = COMPANIES[company]["cik"]

    filings = []
    for i, form in enumerate(recent["form"]):
        if form != "10-K":  # skips 10-Q (quarterly) and 10-K/A (amendments)
            continue
        accession = recent["accessionNumber"][i]
        url = ARCHIVE_URL.format(
            cik=int(cik),  # the archive path drops the leading zeros
            accession=accession.replace("-", ""),
            document=recent["primaryDocument"][i],
        )
        filings.append(
            Filing(
                company=company,
                cik=cik,
                fiscal_year=int(recent["reportDate"][i][:4]),
                accession=accession,
                filed=recent["filingDate"][i],
                url=url,
            )
        )

    filings.sort(key=lambda f: f.filed, reverse=True)
    return filings[:n]


def list_10k_filings(company, n=N_FILINGS):
    """Ask EDGAR for a company's filing history and return its recent 10-Ks."""
    cik = COMPANIES[company]["cik"]
    submissions = json.loads(_get(SUBMISSIONS_URL.format(cik=cik)))
    return parse_10k_filings(submissions, company, n)


def download_filing(filing, raw_dir=RAW_DIR):
    """Save a filing's HTML to disk, skipping the download if it's already there."""
    path = Path(raw_dir) / f"{filing.company}_{filing.fiscal_year}.html"
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_get(filing.url))
    return path


if __name__ == "__main__":
    for company in COMPANIES:
        for filing in list_10k_filings(company):
            path = download_filing(filing)
            size_mb = path.stat().st_size / 1_000_000
            print(f"{company} FY{filing.fiscal_year}  {size_mb:5.1f} MB  {path.name}")
