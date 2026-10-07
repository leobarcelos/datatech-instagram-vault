from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from dtiv.domain.media import DownloadedMedia, NormalizedPost


class Extractor(ABC):
    name: str

    @abstractmethod
    def available(self) -> bool: ...

    @abstractmethod
    def inspect(self, url: str) -> NormalizedPost: ...

    @abstractmethod
    def download(self, url: str, destination: Path) -> list[DownloadedMedia]: ...
