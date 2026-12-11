class ContentFetchError(Exception):
    """A page could not be downloaded."""


class RetryableFetchError(ContentFetchError):
    """A download failure worth one more attempt: timeout, connection error, 5xx or 429."""
