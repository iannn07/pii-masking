from presidio_analyzer import PatternRecognizer, Pattern


class NikRecognizer(PatternRecognizer):
    """
    Recognizer for Indonesian National ID (NIK).
    Format: exactly 16 consecutive digits.

    Note: the new post-2024 NPWP format is also 16 digits. This recognizer
    is intentionally scoped to NIK only; NPWP uses old dot-dash format to
    avoid regex conflicts with NpwpRecognizer.
    """

    PATTERNS = [Pattern("NIK", r"\b[0-9]{16}\b", 0.85)]
    CONTEXT = ["nik", "ktp", "national id", "id number"]

    def __init__(self):
        super().__init__(
            supported_entity="NIK",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
