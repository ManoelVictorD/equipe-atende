"""Verificação de console silencioso do painel (regra 24 / A39).

Abre panel/index.html num navegador headless (Chromium) e lê o console
de verdade: qualquer mensagem (erro, warning, info, log) reprova.

Uso:
    python scripts/console_check.py [--url URL] [--file panel/index.html]

Sem --url, serve o diretório panel/ por HTTP local e abre a página.
Com --url, abre a URL dada (ex.: o GitHub Pages depois do deploy).

Saída: lista as mensagens encontradas ou "CONSOLE SILENCIOSO (0 mensagens)".
Código de saída 0 = silencioso; 1 = há mensagens ou erro ao abrir.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import threading
from pathlib import Path

CHROMIUM_HEADLESS_SHELL = (
    Path.home()
    / ".cache/ms-playwright/chromium_headless_shell-1255"
    / "chrome-headless-shell-linux64/chrome-headless-shell"
)


def check(url: str) -> list[dict[str, str]]:
    from playwright.sync_api import sync_playwright

    messages: list[dict[str, str]] = []
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=str(CHROMIUM_HEADLESS_SHELL),
            args=["--no-sandbox"],
        )
        page = browser.new_page()
        page.on("console", lambda msg: messages.append({"type": msg.type, "text": msg.text}))
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(1500)
        # Interação básica: filtrar, buscar e aprovar um rascunho.
        page.select_option("#filtro-categoria", "venda")
        page.wait_for_timeout(300)
        page.select_option("#filtro-categoria", "")
        page.fill("#busca", "bolo")
        page.wait_for_timeout(300)
        page.fill("#busca", "")
        approve = page.locator(".cartao .btn-salvia").first
        if approve.is_visible():
            approve.click()
        page.wait_for_timeout(500)
        browser.close()
    for error in errors:
        messages.append({"type": "pageerror", "text": error})
    return messages


def serve(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    server = socketserver.TCPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, server.server_address[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica se o console do painel está silencioso.")
    parser.add_argument(
        "--url", default=None, help="URL do painel (padrão: serve panel/ localmente)"
    )
    parser.add_argument("--file", default="panel/index.html", help="arquivo local do painel")
    args = parser.parse_args()

    if args.url:
        url = args.url
        messages = check(url)
    else:
        panel_dir = Path(args.file).resolve().parent
        server, port = serve(panel_dir)
        try:
            messages = check(f"http://127.0.0.1:{port}/index.html")
        finally:
            server.shutdown()

    if not messages:
        print("CONSOLE SILENCIOSO (0 mensagens)")
        return 0
    print(f"CONSOLE COM {len(messages)} MENSAGEM(NS):")
    for message in messages:
        print(f"  [{message['type']}] {message['text']}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
