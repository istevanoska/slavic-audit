"""T-34: choose the columns that hold text in the expected language.

The rule and its limits: notes/T-34.md
"""
import re
import unicodedata

ACCEPT = {"bg": "bg bul bulgarian", "mk": "mk mkd macedonian", "sl": "sl slv slovenian slovene", "hr": "hr hrv croatian",
          "bs": "bs bos bosnian", "sr": "sr srp serbian", "cnr": "cnr montenegrin"}
SHARED = "sh hbs bcs bcms"             # names that cover hr, bs, sr and cnr together
ACCEPT = {k: set((v if k in ("bg", "mk", "sl") else f"{v} {SHARED}").split()) for k, v in ACCEPT.items()}
ACCEPT["sh"] = ACCEPT["hr"] | ACCEPT["bs"] | ACCEPT["sr"] | ACCEPT["cnr"]
# Codes that are also English words (it, no, is, id, ...) are left out.
OTHER = set("""en eng english de deu ger german fr fra fre french es spa spanish ita italian pt por portuguese ru rus russian
    uk ukr ukrainian pl pol polish cs ces cze czech sk slk slovak nl nld dutch hu hun hungarian ro ron romanian el ell greek
    tr tur turkish sq sqi albanian fi fin finnish sv swe swedish da dan danish nb nob norwegian et est estonian lt lit
    lithuanian lv lav latvian ar ara arabic he heb hebrew hi hin hindi zh zho chinese ja jpn japanese ko kor korean
    vi vie vietnamese la lat latin ca cat catalan""".split()).union(*ACCEPT.values())
LANGUAGE_KEYS = {"lang", "language", "locale", "langs", "languages"}
NOT_A_LANGUAGE = {"und", "unk", "mul", "all", "zxx", "na", "yes", "no", "nan"}
METADATA = {"id", "ids", "uuid", "url", "urls", "uri", "link", "path", "file", "filename", "license", "author", "date", "timestamp",
            "hash", "label", "labels", "metadata", "provenance", "audit", "role"}


def tokens(name):
    return re.findall(r"[a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", name).lower())


def is_other(value, accept):
    """True or False if the value names a language, None if it does not."""
    value = " ".join(map(str, value)) if isinstance(value, list) else str(value or "")
    names = set(tokens(value))
    if len(value) > 40 or not names or names <= NOT_A_LANGUAGE:
        return None
    if names & accept:
        return False
    return True if names & OTHER or re.fullmatch(r"[a-z]{2,3}([-_][A-Za-z]{2,4})?", value) else None


def other_columns(record, accept):
    """The keys of a record whose text is in another language, by its own language fields."""
    whole, skip = [], set()
    for key, value in record.items():
        prefix = re.sub(r"[_\-. ]?(lang|language|locale)s?([_\-. ]?(code|id|name))?$", "", key, flags=re.I)
        if prefix == key and not set(tokens(key)) & LANGUAGE_KEYS:
            continue
        answer = is_other(value, accept)
        beside = {k for k in record if prefix and k != key and k.lower().startswith(prefix.lower())}
        if beside:                       # sourceLang belongs to sourceString
            skip |= beside if answer else set()
        elif answer is not None:
            whole.append(answer)
    if whole and all(whole):             # a pair such as "hr-pt" still names our language
        short = [v for v in record.values() if isinstance(v, str) and len(v) <= 20]
        if not any(set(tokens(v)) & accept for v in short):
            return set(record)
    return skip


def leaves(value, path, accept):
    """(column, text) for every string; the text is None when it is marked as another language."""
    if isinstance(value, dict):
        skip = other_columns(value, accept)
        for key, v in value.items():
            for column, text in leaves(v, f"{path}.{key}" if path else str(key), accept):
                yield column, None if key in skip else text
    elif isinstance(value, list) and value and all(isinstance(v, str) for v in value):
        words = sum(len(v.split()) for v in value)
        yield from ((path, v) for v in ([" ".join(value)] if words < 2 * len(value) else value))
    elif isinstance(value, list):
        for v in value:
            yield from leaves(v, path, accept)
    elif isinstance(value, str) and value.strip():
        yield path, value


def is_text(value):
    """At least three words, and mostly letters. Any script counts, because the text may be in a wrong language."""
    letters = lambda s: sum(unicodedata.category(c)[0] in "LM" for c in s)
    words = [w for w in value.split() if "://" not in w and letters(w) >= 2]
    no_spaces = len(re.findall(r"[\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff]", value))     # Thai, Lao, Japanese, Chinese
    return (len(words) >= 3 or no_spaces >= 10) and letters(value) >= 0.6 * len("".join(value.split()))


def is_tags(texts):
    """A few words used over and over, such as NOUN VERB ADP."""
    words = [w for t in texts for w in t.split()]
    return len(set(words)) <= min(30, 0.25 * len(words))


def templates(column):
    """The column name with one part left out at a time: hr.caption gives *.caption and hr.*
    The script is dropped, so that mkd_Cyrl is like ban_Latn."""
    parts = re.split(r"([./_-])", re.sub(r"(?<![A-Za-z])([a-z]{2,3})[_-][A-Z][a-z]{3}(?![A-Za-z])", r"\1", column))
    return {("".join(parts[:i] + ["*"] + parts[i + 1:]), parts[i]) for i in range(0, len(parts), 2)}


def split_columns(rows, language):
    """{column: (reason it is skipped or "", [(row number, text)])}"""
    accept, columns = ACCEPT[language], {}
    for number, row in enumerate(rows):
        for column, text in leaves(row, "", accept):
            columns.setdefault(column, []).append((number, text))
    ours = {t for c in columns for t, part in templates(c) if part.lower() in accept}
    result = {}
    for column, found in columns.items():
        names, values = set(tokens(column)), [(n, t) for n, t in found if t is not None]
        beside_ours = any(t in ours and re.fullmatch(r"[a-z]{2,3}", part) for t, part in templates(column))
        texts = [t for _, t in values]
        if names & METADATA:
            reason = "metadata name"
        elif not names & accept and "non" not in names and (names & OTHER or beside_ours):
            reason = "other language in the name"
        elif not values:
            reason = "marked as another language"
        elif sum(map(is_text, texts)) < 0.5 * len(texts):
            reason = "not sentences"
        elif len(texts) >= 5 and len(set(texts)) <= 0.2 * len(texts):
            reason = "repeated values"
        elif is_tags(texts):
            reason = "tags"
        else:
            reason = ""
        result[column] = (reason, values)
    return result
