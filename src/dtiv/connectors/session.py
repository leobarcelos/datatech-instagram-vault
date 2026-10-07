from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BrowserSessionConfig:
    """Authentication source used by external extractors.

    DTIV never stores an Instagram password. For the current Windows development
    builds we reuse the dedicated browser session that already exists on the
    machine. The browser can be overridden with DTIV_COOKIE_BROWSER or disabled
    with values such as 'none'/'off'.
    """

    browser: str | None = "firefox"

    @classmethod
    def from_env(cls) -> "BrowserSessionConfig":
        raw = os.environ.get("DTIV_COOKIE_BROWSER", "firefox").strip()
        if raw.lower() in {"", "none", "off", "disabled", "0"}:
            return cls(browser=None)
        return cls(browser=raw)

    @property
    def label(self) -> str:
        return f"browser:{self.browser}" if self.browser else "public"

    def gallery_dl_args(self) -> list[str]:
        if not self.browser:
            return []
        return ["--cookies-from-browser", self.browser]

    def ytdlp_args(self) -> list[str]:
        if not self.browser:
            return []
        return ["--cookies-from-browser", self.browser]

    def auth_help(self) -> str:
        if not self.browser:
            return (
                "A análise pública não retornou metadados suficientes. "
                "Configure DTIV_COOKIE_BROWSER para um navegador autenticado."
            )
        return (
            f"O DTIV tentou reutilizar a sessão do {self.browser}. "
            f"Confirme que o Instagram está logado nesse navegador e feche o {self.browser} "
            "antes de tentar novamente, para que os cookies possam ser lidos com segurança."
        )
