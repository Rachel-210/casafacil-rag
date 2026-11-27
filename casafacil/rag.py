"""Núcleo do CasaFácil: embeddings + ChromaDB + RAG com Gemini."""
import os, uuid, json, time
import numpy as np
import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
try:
    _opts = types.HttpOptions(timeout=25000, retry_options=types.HttpRetryOptions(attempts=1))
except Exception:  # versões antigas do SDK
    _opts = types.HttpOptions(timeout=25000)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"), http_options=_opts)
EMBED_MODEL = "gemini-embedding-001"
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.8-flash")
db = chromadb.PersistentClient(path="chroma_db")
col = db.get_or_create_collection("problemas", metadata={"hnsw:space": "cosine"})
CAMPOS = [("titulo", ""), ("aparelho", "Outro"), ("dificuldade", "Médio"), ("custo", 0),
          ("sintoma", ""), ("causa", ""), ("solucao", "")]


def embed(texto, tarefa="RETRIEVAL_DOCUMENT"):
    r = _tentar(lambda: client.models.embed_content(
        model=EMBED_MODEL, contents=texto, config=types.EmbedContentConfig(task_type=tarefa)))
    return r.embeddings[0].values


def _doc(i):
    return f"{i['aparelho']}: {i['titulo']}. Sintoma: {i['sintoma']} Causa: {i['causa']} Solução: {i['solucao']}"


def add_problem(i):
    meta = {k: (i.get(k) if i.get(k) not in (None, "") else d) for k, d in CAMPOS}
    meta["custo"] = int(meta["custo"])
    id_ = str(uuid.uuid4())
    col.add(ids=[id_], documents=[_doc(meta)], embeddings=[embed(_doc(meta))], metadatas=[meta])
    return id_


def seed(path="seed_problemas.json"):
    if col.count() > 0:
        return 0
    dados = json.load(open(path, encoding="utf-8"))
    for i in dados:
        add_problem(i)
    return len(dados)


def search(pergunta, k=3, qemb=None):
    qemb = qemb or embed(pergunta, "RETRIEVAL_QUERY")
    r = col.query(query_embeddings=[qemb], n_results=min(k, max(col.count(), 1)))
    return [{**m, "texto": d, "similaridade": round(1 - dist, 3)}
            for d, m, dist in zip(r["documents"][0], r["metadatas"][0], r["distances"][0])]


def _tentar(fn, tentativas=3):
    """Repete em erros temporários (503/429) com espera curta."""
    for n in range(tentativas):
        try:
            return fn()
        except Exception as e:
            temp = any(x in str(e) for x in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED"))
            if not temp or n == tentativas - 1:
                raise
            time.sleep(2 * (n + 1))


def listar_modelos():
    """Modelos de texto disponíveis na conta (lite primeiro: costumam ter cota maior)."""
    try:
        nomes = [m.name.replace("models/", "") for m in client.models.list()
                 if "generateContent" in (m.supported_actions or []) and "gemini" in m.name
                 and any(x in m.name for x in ("flash", "lite"))
                 and not any(x in m.name for x in ("image", "tts", "live", "audio", "embedding", "robotics"))]
    except Exception:
        return []
    return sorted(nomes, key=lambda n: ("lite" not in n, "preview" in n or "omni" in n, n))


def _alternativos():
    return [n for n in listar_modelos() if n != LLM_MODEL][:4]


def testar_modelos(maximo=6):
    """Testa cada modelo com uma chamada mínima. Retorna [(modelo, ok, mensagem)]."""
    out = []
    for m in listar_modelos()[:maximo]:
        t0 = time.time()
        try:
            txt = client.models.generate_content(model=m, contents="Responda apenas: OK").text
            out.append((m, bool(txt), f"{time.time()-t0:.1f} s"))
        except Exception as e:
            out.append((m, False, str(e)[:110]))
    return out


def usar_modelo(nome):
    global LLM_MODEL
    LLM_MODEL = nome


def resposta_offline(trechos):
    """Plano B sem IA generativa: monta a resposta direto do caso mais similar."""
    t = trechos[0]
    aviso = ("\n\n**Quando chamar um profissional**\nEste caso é classificado como *chame técnico*. "
             "Desligue o aparelho da tomada e não tente consertar sozinho."
             if t["dificuldade"] == "Chame técnico" else
             "\n\n**Quando chamar um profissional**\nSe o problema persistir depois dessas ações, procure um técnico.")
    return (f"**O que pode ser** [Caso 1]\n{t['causa']}\n\n**Passo a passo** [Caso 1]\n{t['solucao']}{aviso}\n\n"
            "_Segurança: desligue o aparelho da tomada antes de qualquer verificação._")


def _gerar(prompt, limite=70):
    """Gera texto com prazo total. Falha com mensagem clara em vez de ficar travado."""
    global LLM_MODEL
    t0, erros, tentados = time.time(), [], []
    fila = [LLM_MODEL]
    while fila and time.time() - t0 < limite:
        m = fila.pop(0); tentados.append(m)
        try:
            txt = client.models.generate_content(model=m, contents=prompt).text
            if txt:
                LLM_MODEL = m
                return txt
            erros.append(f"{m}: resposta vazia")
        except Exception as e:
            erros.append(f"{m}: {str(e)[:140]}")
            if "503" in str(e):
                time.sleep(2)
        if not fila and len(tentados) == 1:
            fila = _alternativos()
    raise RuntimeError(" | ".join(erros) or "tempo esgotado")


def montar_prompt(pergunta, trechos):
    if not trechos:
        return f"Ajude com este problema doméstico, em português e markdown: {pergunta}"
    ctx = "\n\n".join(f"[Caso {n+1}] {t['texto']}" for n, t in enumerate(trechos))
    return ("Você é um assistente doméstico prestativo. Use APENAS os casos abaixo para ajudar "
            "com o problema. Cite a fonte de cada dica (ex.: [Caso 1]). Se nenhum caso for "
            f"relevante, diga isso.\n\nCASOS:\n{ctx}\n\nPROBLEMA: {pergunta}\n\n"
            "Responda em português simples, em markdown, com: **O que pode ser**, "
            "**Passo a passo**, **Quando chamar um profissional**. Alerte sobre segurança "
            "(desligar da tomada, gás, eletricidade) quando for o caso.")


def answer(pergunta, k=3, usar_rag=True, qemb=None):
    trechos = search(pergunta, k, qemb) if usar_rag else []
    return _gerar(montar_prompt(pergunta, trechos)), trechos


def all_problems():
    r = col.get(include=["metadatas", "embeddings"])
    return [dict(m, id=i) for m, i in zip(r["metadatas"], r["ids"])], np.array(r["embeddings"])


def pca2d(M, extra=None):
    mu = M.mean(0)
    _, _, vt = np.linalg.svd(M - mu, full_matrices=False)
    return (M - mu) @ vt[:2].T, ((np.array(extra) - mu) @ vt[:2].T if extra is not None else None)
