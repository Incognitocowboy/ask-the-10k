"""Score retrieval: did the right chunk come back, and how high?"""

import re


def is_hit(chunk, question):
    """Does this chunk answer the question?

    Number questions ("answer" is set): the chunk is from the right company and
    contains that exact number. Later reports repeat last year's figures, so the
    number counts wherever it appears.
    Other questions: the chunk is from the right company, year and section, and
    contains every word in "keywords" (if given), since one Risk Factors section
    can be 40 chunks long and only a few are about the topic asked.
    """
    if chunk.company != question["company"]:
        return False
    if question.get("answer"):
        # Whole numbers only: "42,000" must not match inside "142,000".
        pattern = rf"(?<![\d,.]){re.escape(question['answer'])}(?![\d]|,\d)"
        return re.search(pattern, chunk.text) is not None
    if chunk.fiscal_year != question["fiscal_year"] or chunk.item not in question["items"]:
        return False
    text = chunk.text.lower()
    return all(word.lower() in text for word in question.get("keywords", []))


def recall_at_k(results, question, k):
    """1.0 if any of the first k results is a hit, else 0.0."""
    return float(any(is_hit(c, question) for c in results[:k]))


def reciprocal_rank(results, question):
    """1/position of the first hit (1.0 = first place), or 0.0 if none."""
    for position, chunk in enumerate(results, 1):
        if is_hit(chunk, question):
            return 1 / position
    return 0.0
