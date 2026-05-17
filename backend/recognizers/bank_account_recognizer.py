from presidio_analyzer import PatternRecognizer, Pattern


class BankAccountRecognizer(PatternRecognizer):
    """
    Recognizer for Indonesian bank account numbers.

    Covers two formats used in this POC:
    1. IBAN-style: ID12 3456 7890 1234 5678 90  (country prefix + space-grouped digits)
    2. Local format: 10–16 consecutive digits (BCA, Mandiri, BNI account numbers)

    Pattern 1 is higher confidence because it has the structural ID prefix.
    Pattern 2 is lower confidence to avoid false-positives against NIK — deduplication
    in masking.py keeps the highest-score entity per span, so NIK (0.85) wins over
    this recognizer (0.60) when both match the same 16-digit span.
    """

    PATTERNS = [
        Pattern(
            "BANK_ACCOUNT_IBAN_STYLE",
            r"\bID\d{2}(?:\s+\d{4}){4}\s+\d{2}\b",
            0.90,
        ),
        Pattern(
            "BANK_ACCOUNT_LOCAL",
            r"\b\d{10,16}\b",
            0.60,
        ),
    ]
    CONTEXT = ["bank account", "account number", "bank_account", "rekening", "norek"]

    def __init__(self):
        super().__init__(
            supported_entity="BANK_ACCOUNT",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
