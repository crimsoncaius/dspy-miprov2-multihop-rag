"""Answer metric shared by evaluation and MIPROv2.

MultiHop-RAG gold answers are short spans (entity names, yes/no, dates, or
"Insufficient information"). A prediction is correct when, after
normalization, it matches the gold by any of:

  1. exact match;
  2. whole-word containment in EITHER direction — "Everton" matches
     "Everton Football Club" and vice versa (gold answers are short spans, so
     a contained span is the same answer, not a coincidental substring);
  3. same yes/no polarity — the corpus labels affirmative/negative answers
     inconsistently ("Yes" / "Agree" / "True" / "Consistent") so we treat a
     family of affirmatives (and of negatives) as equivalent. Opposite
     polarities never match, so a real Yes-vs-No error still counts as wrong.

Every rule only ever counts MORE predictions correct than plain exact match;
none can flip a previously-correct answer to wrong.
"""

import re
import string

_ARTICLES = re.compile(r"\b(a|an|the)\b")
_PUNCT = str.maketrans("", "", string.punctuation)

# Yes/no equivalence classes — the polarity words the dataset uses interchangeably.
_AFFIRM = {"yes", "true", "agree", "agreement", "agrees", "consistent", "correct"}
_NEGATE = {"no", "false", "disagree", "disagreement", "disagrees", "inconsistent", "incorrect"}


def normalize(text):
    text = str(text).lower().translate(_PUNCT)
    text = _ARTICLES.sub(" ", text)
    return " ".join(text.split())


def _polarity(text):
    """'pos' / 'neg' if the text is essentially a yes/no polarity word, else None.

    Requires the polarity tokens to be unambiguous: a text mixing affirmative
    and negative words (or containing neither) resolves to None so it falls
    through to the span-matching rules instead.
    """
    toks = set(text.split())
    pos, neg = toks & _AFFIRM, toks & _NEGATE
    if pos and not neg:
        return "pos"
    if neg and not pos:
        return "neg"
    return None


def _contains(haystack, needle):
    return re.search(rf"\b{re.escape(needle)}\b", haystack) is not None


def answer_match(example, pred, trace=None):
    gold = normalize(example.answer)
    guess = normalize(getattr(pred, "answer", ""))
    if not gold or not guess:
        return False
    if guess == gold:
        return True
    # yes/no polarity equivalence (Yes == Agree == True == Consistent, etc.)
    gp, pp = _polarity(gold), _polarity(guess)
    if gp is not None and gp == pp:
        return True
    # whole-word containment in either direction (short spans -> same answer)
    return _contains(guess, gold) or _contains(gold, guess)
