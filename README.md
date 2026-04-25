# Captador de Leads

Ferramenta em Python para buscar empresas, extrair dados publicos e organizar leads em CSV.

## Funcionalidades

- Busca de empresas por termo no Google Maps via SerpAPI.
- Coleta de site, telefone e endereco quando disponiveis.
- Rotina separada para leitura de URLs e raspagem basica.
- Painel simples para visualizar os leads gerados.

## Tecnologias

- Python
- Requests / BeautifulSoup
- SerpAPI
- Streamlit

## Como rodar

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Preencha `SERP_API_KEY` no arquivo `.env`.

```bash
python app.py
```

## Observacao

Arquivos gerados como `leads.csv`, banco local, cache e ambiente virtual foram removidos da versao publica.
