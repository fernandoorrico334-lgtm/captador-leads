import os

from dotenv import load_dotenv
from serpapi import GoogleSearch


load_dotenv()

SERP_API_KEY = os.getenv("SERP_API_KEY", "")


def buscar_empresas_web(consulta: str, limite: int = 10):
    if not SERP_API_KEY:
        raise RuntimeError("Configure SERP_API_KEY no arquivo .env antes de buscar empresas.")

    params = {
        "engine": "google_maps",
        "q": consulta,
        "type": "search",
        "api_key": SERP_API_KEY,
    }

    search = GoogleSearch(params)
    results = search.get_dict()

    locais = results.get("local_results", [])
    empresas = []

    for local in locais[:limite]:
        site = local.get("website")
        telefone = local.get("phone")
        endereco = local.get("address")
        nome = local.get("title")

        if not site:
            continue

        empresas.append({
            "empresa_encontrada": nome,
            "site": site,
            "telefone": telefone,
            "endereco": endereco,
        })

    return empresas
