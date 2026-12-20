"""Score retrieval: did the right chunk come back, and how high?"""


def is_hit(chunk, question):
    """Does this chunk answer the question?

    Number questions ("answer" is set): the chunk is from the right company and
    contains that exact number. Later reports repeat last year's figures, so the
    number counts wherever it appears.
    Other questions: the chunk is from the right company, year and section.
    """
    if chunk.company != question["company"]:
        return False
    if question.get("answer"):
        return question["answer"] in chunk.text
    return chunk.fiscal_year == question["fiscal_year"] and chunk.item in question["items"]


def recall_at_k(results, question, k):
    """1.0 if any of the first k results is a hit, else 0.0."""
    return float(any(is_hit(c, question) for c in results[:k]))


def reciprocal_rank(results, question):
    """1/position of the first hit (1.0 = first place), or 0.0 if none."""
    for position, chunk in enumerate(results, 1):
        if is_hit(chunk, question):
            return 1 / position
    return 0.0
