import re

import snowballstemmer

# Hand-written and small on purpose. "lesson" is here because every question says it
# and the lesson number is handled by the query parser as a filter.
STOPWORDS = frozenset(
    """a about an and are as at be by do does for from how i in is it its of on or s
    should that the their there these this to was we what when where which who with
    you your lesson lessons""".split()
)

BLANK_PLACEHOLDER = re.compile(r"\\boxed\{\\phantom\{[^}]*\}\}")
LATEX_COMMAND = re.compile(r"\\[a-zA-Z]+")
UNDERSCORE_RUN = re.compile(r"_{2,}")
STEMMER = snowballstemmer.stemmer("english")
TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def normalize(text: str) -> list[str]:
    """Turns text into search tokens: lowercase, no LaTeX commands or blanks, no stopwords, stemmed.

    Stemming cuts words to a common root, so "cookies" and "cookie" are the same token.

    Used for both the indexed chunks and the question, so the two sides match.
    The chunk's own text is never changed; this builds a separate copy.
    """
    text = BLANK_PLACEHOLDER.sub(" ", text)
    text = LATEX_COMMAND.sub(" ", text)
    text = UNDERSCORE_RUN.sub(" ", text)
    words = (word for word in TOKEN.findall(text.lower()) if word not in STOPWORDS)
    return [STEMMER.stemWord(word) for word in words]
