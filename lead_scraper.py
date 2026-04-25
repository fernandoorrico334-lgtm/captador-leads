import requests
from bs4 import BeautifulSoup
import re
import csv
import os
from urllib.parse import urljoin

ARQUIVO_URLS = "urls.txt"
ARQUIVO_CSV = "leads.csv"

EXTENSOES_INVALIDAS = (
    ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".pdf"
)

PALAVRAS_CONTATO = [
    "contato", "contact", "fale-conosco", "atendimento", "fale conosco"
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}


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
        numero = re.sub(r"\D", "", telefone)

        # Remove +55
        if numero.startswith("55") and len(numero) >= 12:
            numero = numero[2:]

        # Apenas 10 ou 11 dígitos
        if len(numero) not in [10, 11]:
            continue

        # DDD válido
        ddd = int(numero[:2])
        if ddd < 11 or ddd > 99:
            continue

        # Evita números repetidos tipo 11111111
        if len(set(numero[2:])) <= 2:
            continue

        # Celular começa com 9
        if len(numero) == 11 and numero[2] != "9":
            continue

        telefones_validos.append(numero)

    return sorted(set(telefones_validos))

def extrair_contatos(html: str) -> tuple[list[str], list[str]]:
    emails = extrair_emails(html)
    telefones = extrair_telefones(html)
    return emails, telefones


def buscar_link_contato(soup: BeautifulSoup, url_base: str) -> str | None:
    for link in soup.find_all("a", href=True):
        texto = link.get_text(" ", strip=True).lower()
        href = link["href"].lower()

        for palavra in PALAVRAS_CONTATO:
            if palavra in texto or palavra in href:
                return urljoin(url_base, link["href"])

    return None


def site_protegido(html: str, titulo: str) -> bool:
    texto = f"{titulo} {html[:3000]}".lower()

    sinais = [
        "verifying your browser",
        "please wait a few seconds",
        "cloudflare",
        "captcha",
        "access denied",
        "checking your browser"
    ]

    return any(sinal in texto for sinal in sinais)


def processar_url(url: str) -> dict:
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()

    html = response.text
    soup = BeautifulSoup(html, "html.parser")

    nome_empresa = soup.title.string.strip() if soup.title and soup.title.string else "Não encontrado"
    pagina_usada = url

    if site_protegido(html, nome_empresa):
        return {
            "empresa": nome_empresa,
            "url": url,
            "pagina_analisada": pagina_usada,
            "emails": [],
            "telefones": [],
            "status": "PROTEGIDO"
        }

    emails, telefones = extrair_contatos(html)

    if not emails and not telefones:
        link_contato = buscar_link_contato(soup, url)

        if link_contato:
            try:
                response_contato = requests.get(link_contato, headers=HEADERS, timeout=10)
                response_contato.raise_for_status()

                html_contato = response_contato.text
                pagina_usada = link_contato

                if site_protegido(html_contato, nome_empresa):
                    return {
                        "empresa": nome_empresa,
                        "url": url,
                        "pagina_analisada": pagina_usada,
                        "emails": [],
                        "telefones": [],
                        "status": "PROTEGIDO"
                    }

                emails, telefones = extrair_contatos(html_contato)

            except requests.RequestException:
                return {
                    "empresa": nome_empresa,
                    "url": url,
                    "pagina_analisada": link_contato,
                    "emails": [],
                    "telefones": [],
                    "status": "ACESSO_NEGADO"
                }

    status = "OK" if emails or telefones else "SEM CONTATO"

    return {
        "empresa": nome_empresa,
        "url": url,
        "pagina_analisada": pagina_usada,
        "emails": emails,
        "telefones": telefones,
        "status": status
    }


def main():
    if not os.path.exists(ARQUIVO_URLS):
        print("Arquivo urls.txt não encontrado.")
        return

    with open(ARQUIVO_URLS, "r", encoding="utf-8") as f:
        urls = [linha.strip() for linha in f if linha.strip()]

    if not urls:
        print("O arquivo urls.txt está vazio.")
        return

    arquivo_existe = os.path.exists(ARQUIVO_CSV)

    with open(ARQUIVO_CSV, "w", newline="", encoding="utf-8") as arquivo:
        writer = csv.writer(arquivo, delimiter=";")

        writer.writerow([
            "empresa",
            "url",
            "pagina_analisada",
            "emails",
            "telefones",
            "status"
        ])

        for url in urls:
            print(f"\nProcessando: {url}")

            try:
                resultado = processar_url(url)

                print("Empresa:", resultado["empresa"])
                print("Página analisada:", resultado["pagina_analisada"])
                print(
                    "E-mails:",
                    " | ".join(resultado["emails"]) if resultado["emails"] else "Nenhum encontrado"
                )
                print(
                    "Telefones:",
                    " | ".join([str(t) for t in resultado["telefones"]]) if resultado["telefones"] else "Nenhum encontrado"
                )
                print("Status:", resultado["status"])

                writer.writerow([
                    resultado["empresa"],
                    resultado["url"],
                    resultado["pagina_analisada"],
                    " | ".join(resultado["emails"]),
                    " | ".join([str(t) for t in resultado["telefones"]]),
                    resultado["status"]
                ])

            except Exception as e:
                print(f"Erro ao processar {url}: {e}")

                writer.writerow([
                    "Erro",
                    url,
                    "",
                    "",
                    "",
                    "ERRO"
                ])

    print("\nProcessamento finalizado. Leads salvos em leads.csv")


if __name__ == "__main__":
    main()