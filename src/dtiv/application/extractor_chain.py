from __future__ import annotations

from pathlib import Path

from dtiv.connectors.base import Extractor
from dtiv.domain.errors import ExtractorError
from dtiv.domain.media import DownloadedMedia, NormalizedPost


class ExtractorChain:
    def __init__(self, extractors: list[Extractor]):
        self.extractors = extractors

    def inspect(self, url: str) -> tuple[Extractor, NormalizedPost]:
        failures: list[str] = []
        for extractor in self.extractors:
            if not extractor.available():
                failures.append(f"{extractor.name}: unavailable")
                continue
            try:
                post = extractor.inspect(url)
                if not post.has_valid_identity:
                    failures.append(f"{extractor.name}: metadata sem username")
                    continue
                return extractor, post
            except Exception as exc:  # connector boundary: normalize external failures
                failures.append(f"{extractor.name}: {exc}")
        raise ExtractorError("Nenhum extractor conseguiu obter metadados válidos. " + " | ".join(failures))

    def download(self, url: str, destination: Path, preferred: Extractor | None = None) -> tuple[str, list[DownloadedMedia]]:
        candidates = []
        if preferred is not None:
            candidates.append(preferred)
        candidates.extend(ext for ext in self.extractors if ext is not preferred)

        failures: list[str] = []
        for extractor in candidates:
            if not extractor.available():
                continue
            try:
                return extractor.name, extractor.download(url, destination)
            except Exception as exc:
                failures.append(f"{extractor.name}: {exc}")
        raise ExtractorError("Nenhum extractor conseguiu baixar a mídia. " + " | ".join(failures))
