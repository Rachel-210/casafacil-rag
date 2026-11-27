"""API de ingestão — chamada pelo n8n para indexar novos problemas."""
from fastapi import FastAPI
from pydantic import BaseModel
import rag

app = FastAPI(title="CasaFácil API")

class Problema(BaseModel):
    titulo: str
    aparelho: str = "Outro"
    dificuldade: str = "Médio"
    custo: int = 0
    sintoma: str
    causa: str = ""
    solucao: str = ""

@app.post("/problemas")
def criar(p: Problema):
    return {"id": rag.add_problem(p.model_dump()), "total": rag.col.count()}

@app.get("/buscar")
def buscar(q: str, k: int = 3):
    return rag.search(q, k)
