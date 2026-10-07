class DtivError(Exception):
    code = "UNKNOWN"


class AuthenticationRequired(DtivError):
    code = "AUTH_REQUIRED"


class MediaUnavailable(DtivError):
    code = "MEDIA_UNAVAILABLE"


class ExtractorError(DtivError):
    code = "EXTRACTOR_ERROR"


class MetadataIncomplete(ExtractorError):
    code = "METADATA_INCOMPLETE"


class InvalidInstagramUrl(DtivError):
    code = "INVALID_URL"
