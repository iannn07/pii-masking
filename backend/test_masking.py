"""
M2 smoke test — run with: python test_masking.py (from backend/ directory)
No test framework required. Prints PASS/FAIL for each assertion.
Requires: pip install -r requirements.txt && python -m spacy download en_core_web_lg
"""

import re
import sys

from services.masking import mask, validate_tokens, demask

SAMPLE = {
    "name": "Budi Santoso",
    "email": "budi.santoso@email.com",
    "phone": "+62 812 3456 7890",
    "nik": "3171012345678901",
    "npwp": "12.345.678.9-012.345",
    "bank_account": "ID12 3456 7890 1234 5678 90",
}

# Convert sample dict to a flat string resembling a serialised row.
SAMPLE_TEXT = (
    f"name: {SAMPLE['name']}, "
    f"email: {SAMPLE['email']}, "
    f"phone: {SAMPLE['phone']}, "
    f"nik: {SAMPLE['nik']}, "
    f"npwp: {SAMPLE['npwp']}, "
    f"bank_account: {SAMPLE['bank_account']}"
)

GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"
PASS = f"{GREEN}PASS{RESET}"
FAIL = f"{RED}FAIL{RESET}"

failures = 0


def check(label: str, condition: bool, detail: str = "") -> None:
    global failures
    status = PASS if condition else FAIL
    suffix = f" -- {detail}" if detail and not condition else ""
    print(f"  [{status}] {label}{suffix}")
    if not condition:
        failures += 1


print("\n=== M2 Masking Smoke Test ===\n")
print(f"Input text:\n  {SAMPLE_TEXT}\n")

# -- Step 1: mask -------------------------------------------------------------
print("1. mask()")
masked_text = ""
mapping: dict = {}
try:
    masked_text, mapping = mask(SAMPLE_TEXT)
    print(f"  Masked:  {masked_text}")
    print(f"  Mapping: {mapping}\n")

    check(
        "At least 5 entities detected",
        len(mapping) >= 5,
        f"got {len(mapping)}: {list(mapping.keys())}",
    )

    # Every original PII value must be absent from masked text.
    for val in SAMPLE.values():
        check(
            f"'{val}' not visible in masked text",
            val not in masked_text,
            f"still found in: {masked_text}",
        )

    # Every token key must appear in the masked text.
    for token in mapping:
        check(
            f"Token {token} present in masked text",
            token in masked_text,
        )

except Exception as exc:
    print(f"  [{FAIL}] mask() raised an exception: {exc}")
    failures += 1

# -- Step 2: validate_tokens --------------------------------------------------
print("\n2. validate_tokens()")
try:
    validation = validate_tokens(masked_text, mapping)
    print(f"  Result: {validation}\n")
    check(
        "valid is True",
        validation["valid"],
        f"missing: {validation['missing_tokens']}",
    )
    check(
        "missing_tokens is empty list",
        validation["missing_tokens"] == [],
        f"got: {validation['missing_tokens']}",
    )
except Exception as exc:
    print(f"  [{FAIL}] validate_tokens() raised an exception: {exc}")
    failures += 1

# -- Step 3: demask -----------------------------------------------------------
print("\n3. demask()")
try:
    restored = demask(masked_text, mapping)
    print(f"  Restored: {restored}\n")

    for val in SAMPLE.values():
        check(
            f"'{val}' restored in demasked text",
            val in restored,
            f"not found in: {restored}",
        )

    # No tokens should remain after demasking.
    leftover = re.findall(r"\[[A-Z_]+_\d+\]", restored)
    check(
        "No tokens remain after demask",
        leftover == [],
        f"leftover: {leftover}",
    )

except Exception as exc:
    print(f"  [{FAIL}] demask() raised an exception: {exc}")
    failures += 1

# -- Step 4: validate_tokens -- missing token detection ----------------------
print("\n4. validate_tokens() -- missing token detection")
try:
    if mapping:
        first_token = next(iter(mapping))
        degraded = masked_text.replace(first_token, "[REDACTED]")
        val2 = validate_tokens(degraded, mapping)
        check(
            "valid is False when a token is missing",
            not val2["valid"],
            f"got valid={val2['valid']}",
        )
        check(
            f"missing_tokens contains {first_token}",
            first_token in val2["missing_tokens"],
            f"got: {val2['missing_tokens']}",
        )
    else:
        print("  (skipped -- no mapping produced in step 1)")
except Exception as exc:
    print(f"  [{FAIL}] validate_tokens missing-token check raised: {exc}")
    failures += 1

# -- Summary ------------------------------------------------------------------
print("\n" + "=" * 40)
if failures == 0:
    print(f"  [{PASS}]  All assertions passed.")
else:
    print(f"  [{FAIL}]  {failures} assertion(s) failed.")
print("=" * 40 + "\n")

sys.exit(failures)
