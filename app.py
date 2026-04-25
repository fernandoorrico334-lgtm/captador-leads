from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from scraper import processar_url

app = FastAPI(
    title="Captador de Leads API",
    description="API para extração de leads a partir de URLs",
    version="1.0.0"
)

class URLRequest(BaseModel):
    url: str

@app.get("/")
def home():
    return {
        "mensagem": "API do Captador de Leads online"
    }

@app.post("/extrair")
def extrair_lead(dados: URLRequest):
    try:
        resultado = processar_url(dados.url)
        return resultado
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))