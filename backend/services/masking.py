import re
from collections import defaultdict

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry

from recognizers.nik_recognizer import NikRecognizer
from recognizers.npwp_recognizer import NpwpRecognizer
from recognizers.bank_account_recognizer import BankAccountRecognizer


# Entity types that are NOT PII and should pass through to the LLM unmasked.
# DATE_TIME and similar are needed for temporal reasoning (e.g. "overdue invoices").
_NON_PII_ENTITIES: set[str] = {"DATE_TIME", "DATE", "TIME", "CARDINAL", "ORDINAL",
                                "MONEY", "PERCENT", "QUANTITY", "URL"}


def build_analyzer() -> AnalyzerEngine:
    """Build and return a Presidio AnalyzerEngine with all recognizers registered."""
    registry = RecognizerRegistry()
    registry.load_predefined_recognizers()
    registry.add_recognizer(NikRecognizer())
    registry.add_recognizer(NpwpRecognizer())
    registry.add_recognizer(BankAccountRecognizer())
    return AnalyzerEngine(registry=registry)


# Module-level singleton — built once per process startup.
_analyzer: AnalyzerEngine | None = None


def get_analyzer() -> AnalyzerEngine:
    global _analyzer
    if _analyzer is None:
        _analyzer = build_analyzer()
    return _analyzer


def mask(text: str) -> tuple[str, dict[str, str]]:
    """
    Detect PII entities in *text*, replace each with a labeled token of the
    form [ENTITY_TYPE_INDEX], and return the masked text together with a
    session mapping { "[ENTITY_TYPE_INDEX]": "original_value" }.

    Replacement is performed right-to-left (descending start position) so that
    earlier character offsets remain valid as later spans are substituted.
    """
    analyzer = get_analyzer()
    results = analyzer.analyze(text=text, language="en", score_threshold=0.6)

    # Deduplicate overlapping results — keep the one with highest score.
    results = _deduplicate(results)

    # Sort descending by start so we replace from end of string first.
    results_sorted = sorted(results, key=lambda r: r.start, reverse=True)

    mapping: dict[str, str] = {}
    counters: dict[str, int] = defaultdict(int)
    masked = text

    for result in results_sorted:
        entity_type = result.entity_type
        if entity_type in _NON_PII_ENTITIES:
            continue
        counters[entity_type] += 1
        token = f"[{entity_type}_{counters[entity_type]}]"
        original_value = masked[result.start : result.end]

        # Only create a mapping entry if the token is not yet used
        # (dedup should prevent this, but guard anyway).
        if token not in mapping:
            mapping[token] = original_value

        masked = masked[: result.start] + token + masked[result.end :]

    # Token indices were assigned right-to-left, so [ENTITY_TYPE_1] is actually the
    # *last* entity in the string. Rebuild mapping with left-to-right indices
    # so token numbers read naturally.
    mapping, masked = _reindex_tokens(mapping, masked)

    return masked, mapping


def _deduplicate(results: list) -> list:
    """Remove overlapping Presidio results, keeping highest-score result per span."""
    results = sorted(results, key=lambda r: (r.start, -r.score))
    deduped = []
    last_end = -1
    for r in results:
        if r.start >= last_end:
            deduped.append(r)
            last_end = r.end
    return deduped


def _reindex_tokens(
    mapping: dict[str, str], masked: str
) -> tuple[dict[str, str], str]:
    """
    After right-to-left replacement, token indices are assigned in reverse order.
    This function rebuilds indices so that [ENTITY_TYPE_1] refers to the
    *first* occurrence of that entity type reading left-to-right.

    Strategy: scan masked text left-to-right to discover token insertion order,
    then build a rename table and apply it.
    """
    token_pattern = re.compile(r"\[([A-Z_]+)_(\d+)\]")

    # Find all tokens in left-to-right order as they appear in masked text.
    found_order: list[str] = []
    for match in token_pattern.finditer(masked):
        tok = match.group(0)
        if tok in mapping and tok not in found_order:
            found_order.append(tok)

    # Build rename map: old_token -> new_token with left-to-right index.
    rename: dict[str, str] = {}
    new_counters: dict[str, int] = defaultdict(int)
    for old_token in found_order:
        m = token_pattern.match(old_token)
        if m:
            entity_type = m.group(1)
            new_counters[entity_type] += 1
            new_token = f"[{entity_type}_{new_counters[entity_type]}]"
            rename[old_token] = new_token

    # Apply all renames in one regex pass to avoid sequential str.replace conflicts
    # (e.g. [PERSON_2]→[PERSON_1] then [PERSON_1]→[PERSON_2] would corrupt the text).
    def _apply_rename(match: re.Match) -> str:
        return rename.get(match.group(0), match.group(0))

    new_masked = token_pattern.sub(_apply_rename, masked)
    new_mapping: dict[str, str] = {new_tok: mapping[old_tok] for old_tok, new_tok in rename.items()}

    return new_mapping, new_masked


def validate_tokens(text: str, mapping: dict[str, str]) -> dict:
    """
    Check that every token key in *mapping* is present in *text*.
    Returns { "valid": bool, "missing_tokens": list[str] }.
    """
    missing = [token for token in mapping if token not in text]
    return {"valid": len(missing) == 0, "missing_tokens": missing}


def demask(text: str, mapping: dict[str, str]) -> str:
    """
    Replace every labeled token in *text* with the original value from *mapping*.
    Returns the demasked string.
    """
    result = text
    for token, original in mapping.items():
        result = result.replace(token, original)
    return result
