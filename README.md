# 🏠 CasaFácil — Assistente de problemas domésticos com Banco Vetorial + RAG

Projeto da disciplina **Projeto de Banco de Dados** (Trabalho de Composição — 3ª Nota).

## Objetivo
Quando um aparelho da casa dá defeito, a pessoa não sabe o termo técnico para pesquisar.
O CasaFácil guarda problemas domésticos comuns como **embeddings** e, dado um relato em
linguagem natural ("o ar só sopra vento morno"), **recupera os casos semanticamente
parecidos** e usa IA para gerar um passo a passo **fundamentado nesses casos**, indicando
quando é seguro resolver sozinho e quando chamar um profissional.

## Fluxo RAG
`relato → embedding → busca vetorial (top-k, cosseno) → casos viram contexto do prompt → resposta com citações [Caso N]`

## Telas
- **Visão geral**: KPIs e gráficos com filtros (dificuldade, aparelhos, custo).
- **Perguntar**: exemplos rápidos, etapas visíveis, casos recuperados com similaridade, resposta com RAG e comparação opcional sem RAG.
- **Mapa vetorial**: incorporado ao dashboard (Visão geral), mostrando onde a consulta cai.
- **Base de problemas**: tabela com filtros e cadastro (gera embedding na hora). **Como funciona** e **Status da IA** completam o menu.

## 📸 Capturas de Tela da Versão Final com Banco Poliglota

* **Tela Visão geral:**  
<div align="center">
  <img src="imagens/visao-geral.png" width="900">
</div>

* **Tela Perguntar:**  
<div align="center">
  <img src="imagens/perguntar.png" width="900">
</div>

* **Tela Base de problemas:**
<div align="center">
  <img src="imagens/base-problemas.png" width="900">
</div>

## Tecnologias
Python · ChromaDB · Gemini (embeddings + LLM) · Streamlit · Plotly · Pandas · FastAPI · n8n (bônus)

## Como executar
```bash
python -m venv .venv && .venv\Scripts\activate     # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env      # coloque sua GEMINI_API_KEY (aistudio.google.com)
streamlit run app.py
```
Na primeira execução, clique em **Carregar problemas de exemplo**.
Se o modelo de texto der erro 404, defina `LLM_MODEL=<nome>` no `.env`.

## n8n (bônus)
1. `uvicorn api:app --port 8000`
2. Importe `n8n/workflow_ingestao.json` no n8n.
3. Teste:
```bash
curl -X POST http://localhost:5678/webhook-test/novo-problema -H "Content-Type: application/json" \
 -d '{"titulo":"Ventilador de teto balançando","aparelho":"Ventilador","sintoma":"Balança e faz barulho em velocidade alta","causa":"Pás desalinhadas ou parafusos frouxos","solucao":"Apertar parafusos das pás e do suporte e checar o alinhamento"}'
```
O n8n normaliza os campos e chama `POST /problemas`, que gera o embedding e grava no ChromaDB.
