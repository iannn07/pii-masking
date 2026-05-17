from presidio_analyzer import PatternRecognizer, Pattern


class NpwpRecognizer(PatternRecognizer):
    """
    Recognizer for Indonesian Tax ID — old pre-2024 format only.
    Format: XX.XXX.XXX.X-XXX.XXX (e.g. 12.345.678.9-012.345)

    The new post-2024 format equals NIK (16 digits) and is out of scope
    for this POC to avoid regex conflicts with NikRecognizer.
    """

    PATTERNS = [
        Pattern(
            "NPWP",
            r"\b\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}\b",
            0.90,
        )
    ]
    CONTEXT = ["npwp", "tax id", "taxpayer", "pajak"]

    def __init__(self):
        super().__init__(
            supported_entity="NPWP",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
