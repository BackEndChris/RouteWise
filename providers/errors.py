class ProviderError(Exception):
    """A provider failure that can safely be shown without URLs or credentials."""

    def __init__(self, provider: str, code: str, message: str):
        super().__init__(message)
        self.provider = provider
        self.code = code
        self.message = message
