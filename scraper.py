import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}

EXTENSOES_INVALIDAS = (
    ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".pdf"
)

PALAVRAS_CONTATO = [
    "contato",
    "contact",
    "fale-conosco",
    "fale conosco",
    "atendimento",
    "suporte",
]

CAMINHOS_CONTATO = [
    "/contato",
    "/contact",
    "/fale-conosco",
    "/faleconosco",
    "/atendimento",
    "/empresa",
    "/sobre",
    "/about",
]


def extrair_emails(html: str) -> list[str]:
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html)
    emails_filtrados = []

    for email in emails:
        email_lower = email.lower()

        if email_lower.endswith(EXTENSOES_INVALIDAS):
            continue

        if "%20" in email_lower or "@2x" in email_lower:
            continue

        if any(p in email_lower for p in ["logo", "banner", "image", "icon", "sprite"]):
            continue

        emails_filtrados.append(email)

    return sorted(set(emails_filtrados))


def limpar_telefone(numero: str) -> str:
    return re.sub(r"\D", "", numero)


def extrair_telefones(html: str) -> list[str]:
    candidatos = re.findall(
        r"(?:\+55\s?)?(?:\(?\d{2}\)?\s?)?(?:9?\d{4})-?\d{4}",
        html
    )

    telefones_validos = []

    for telefone in candidatos:
        numero = limpar_telefone(telefone)

        if numero.startswith("55") and len(numero) >= 12:
            numero = numero[2:]

        if len(numero) not in [10, 11]:
            continue

        ddd = numero[:2]
        if not ddd.isdigit():
            continue

        ddd_int = int(ddd)
        if ddd_int < 11 or ddd_int > 99:
            continue

        restante = numero[2:]
        if len(set(restante)) <= 2:
            continue

        telefones_validos.append(numero)

    return sorted(set(telefones_validos))


def extrair_whatsapp(html: str) -> list[str]:
    encontrados = []

    padroes = [
        r"https?://wa\.me/\d+",
        r"https?://api\.whatsapp\.com/send\?phone=\d+",
        r"wa\.me/\d+",
    ]

    for padrao in padroes:
        matches = re.findall(padrao, html, flags=re.IGNORECASE)
        encontrados.extend(matches)

    return sorted(set(encontrados))


def extrair_instagram(html: str) -> list[str]:
    matches = re.findall(
        r"https?://(?:www\.)?instagram\.com/[A-Za-z0-9_.-]+",
        html,
        flags=re.IGNORECASE,
    )
    return sorted(set(matches))


def extrair_facebook(html: str) -> list[str]:
    matches = re.findall(
        r"https?://(?:www\.)?facebook\.com/[A-Za-z0-9_.-]+",
        html,
        flags=re.IGNORECASE,
    )
    return sorted(set(matches))


def extrair_contatos(html: str) -> tuple[list[str], list[str]]:
    return extrair_emails(html), extrair_telefones(html)


def calcular_score(
    emails: list[str],
    telefones: list[str],
    whatsapps: list[str],
    instagrams: list[str],
) -> int:
    score = 0

    if emails:
        score += 40
    if telefones:
        score += 30
    if whatsapps:
        score += 20
    if instagrams:
        score += 10

    return min(score, 100)


def buscar_link_contato(soup: BeautifulSoup, url_base: str) -> str | None:
    for link in soup.find_all("a", href=True):
        texto = link.get_text(" ", strip=True).lower()
        href = link["href"].lower()

        for palavra in PALAVRAS_CONTATO:
            if palavra in texto or palavra in href:
                return urljoin(url_base, link["href"])

    return None


def tentar_paginas_comuns(url_base: str, headers: dict) -> list[tuple[str, str]]:
    paginas = []

    for caminho in CAMINHOS_CONTATO:
        url = urljoin(url_base, caminho)
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200 and response.text:
                paginas.append((url, response.text))
        except requests.RequestException:
            continue

    return paginas


def site_protegido(html: str, titulo: str) -> bool:
    texto = f"{titulo} {html[:3000]}".lower()

    sinais = [
        "verifying your browser",
        "please wait a few seconds",
        "cloudflare",
        "captcha",
        "access denied",
        "checking your browser",
    ]

    return any(sinal in texto for sinal in sinais)


def buscar_html_playwright(url: str) -> str:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        raise RuntimeError(f"Playwright indisponível: {e}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )

        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )

        page = context.new_page()
        page.goto(url, timeout=60000)
        page.wait_for_timeout(5000)

        html = page.content()

        browser.close()
        return html


def processar_url(url: str) -> dict:
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        html = response.text

        if site_protegido(html, ""):
            raise Exception("Protegido")

    except Exception:
        try:
            print("Usando Playwright...")
            html = buscar_html_playwright(url)
        except Exception:
            return {
                "empresa": "Não encontrado",
                "url": url,
                "pagina_analisada": url,
                "emails": [],
                "telefones": [],
                "whatsapps": [],
                "instagrams": [],
                "facebooks": [],
                "score": 0,
                "status": "PLAYWRIGHT_INDISPONIVEL",
            }

    soup = BeautifulSoup(html, "html.parser")
    nome_empresa = (
        soup.title.string.strip()
        if soup.title and soup.title.string
        else "Não encontrado"
    )
    pagina_usada = url

    if site_protegido(html, nome_empresa):
        return {
            "empresa": nome_empresa,
            "url": url,
            "pagina_analisada": pagina_usada,
            "emails": [],
            "telefones": [],
            "whatsapps": [],
            "instagrams": [],
            "facebooks": [],
            "score": 0,
            "status": "PROTEGIDO",
        }

    emails, telefones = extrair_contatos(html)
    whatsapps = extrair_whatsapp(html)
    instagrams = extrair_instagram(html)
    facebooks = extrair_facebook(html)

    if not (emails or telefones or whatsapps or instagrams or facebooks):
        link_contato = buscar_link_contato(soup, url)

        paginas_teste = []

        if link_contato:
            paginas_teste.append(link_contato)

        for pagina_comum, _ in tentar_paginas_comuns(url, HEADERS):
            paginas_teste.append(pagina_comum)

        paginas_teste = list(dict.fromkeys(paginas_teste))

        for pagina in paginas_teste:
            try:
                response_contato = requests.get(pagina, headers=HEADERS, timeout=10)
                response_contato.raise_for_status()

                html_contato = response_contato.text
                pagina_usada = pagina

                if site_protegido(html_contato, nome_empresa):
                    continue

                emails = extrair_emails(html_contato)
                telefones = extrair_telefones(html_contato)
                whatsapps = extrair_whatsapp(html_contato)
                instagrams = extrair_instagram(html_contato)
                facebooks = extrair_facebook(html_contato)

                if emails or telefones or whatsapps or instagrams or facebooks:
                    break

            except requests.RequestException:
                continue

    status = "OK" if (emails or telefones or whatsapps or instagrams or facebooks) else "SEM CONTATO"
    score = calcular_score(emails, telefones, whatsapps, instagrams)

    return {
        "empresa": nome_empresa,
        "url": url,
        "pagina_analisada": pagina_usada,
        "emails": emails,
        "telefones": telefones,
        "whatsapps": whatsapps,
        "instagrams": instagrams,
        "facebooks": facebooks,
        "score": score,
        "status": status,
    }