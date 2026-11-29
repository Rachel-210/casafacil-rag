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

Se a IA generativa estiver indisponível (cota ou instabilidade), o sistema continua funcionando:
a busca vetorial segue ativa e a resposta é montada diretamente do caso mais similar, com aviso na tela.

## Telas
- **Visão geral**: KPIs e gráficos com filtros (aparelho e dificuldade), incluindo o **mapa vetorial** (embeddings projetados em 2D com PCA, mostrando onde a consulta cai).
- **Perguntar**: exemplos rápidos, etapas visíveis, casos recuperados com similaridade, resposta com RAG e comparação opcional sem RAG.
- **Base de problemas**: tabela com filtros e cadastro de novos problemas (gera o embedding na hora).
- **Como funciona**: explicação do fluxo RAG.
- **Status da IA**: testa o embedding e os modelos de texto disponíveis na chave e permite escolher qual usar.

## 📹 Vídeo de Apresentação
* **Link da Apresentação:** https://canva.link/gerrcn6xtoi2qtg

## 📸 Capturas de Tela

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
Python · ChromaDB (banco vetorial, similaridade de cosseno) · Gemini (embeddings + LLM) · Streamlit · Plotly · Pandas · FastAPI · n8n (bônus)

## Estrutura do projeto
```
casafacil/
├── app.py                  # interface Streamlit
├── rag.py                  # embeddings, busca vetorial e geração (RAG)
├── api.py                  # API FastAPI para ingestão (usada pelo n8n)
├── seed_problemas.json     # 14 problemas de exemplo
├── n8n/workflow_ingestao.json
├── .streamlit/config.toml  # tema
├── requirements.txt
└── .env.example
```

## Como executar
Pré-requisitos: Python 3.10+ e uma chave gratuita da API do Gemini (aistudio.google.com).

```bash
python -m venv .venv && .venv\Scripts\activate     # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env      # Linux/Mac: cp .env.example .env  (coloque sua GEMINI_API_KEY)
streamlit run app.py
```

Na primeira execução, a base está vazia: clique em **Carregar problemas de exemplo** para gerar os embeddings.

**Problemas comuns**
- Erro 404 de modelo: abra **Status da IA**, execute o teste e escolha um modelo que funcione. Também é possível definir `LLM_MODEL=<nome>` no `.env`.
- Erro 429 (cota): a cota gratuita acabou. Aguarde alguns minutos; enquanto isso a resposta é montada a partir do caso mais similar.

## n8n (bônus)
O n8n é usado como **canal de entrada automatizado** para a base vetorial: ele recebe um novo
problema por webhook (de qualquer sistema externo), normaliza os campos e chama a API, que gera
o embedding e grava no ChromaDB. O cadastro manual pela tela *Base de problemas* grava direto
no banco; o n8n cobre o cadastro automático, sem abrir o app.

1. Suba a API (em outro terminal, com o ambiente virtual ativo):
```bash
uvicorn api:app --port 8000
```
2. No n8n, importe o arquivo `n8n/workflow_ingestao.json` e clique em **Execute workflow** (modo de teste).
3. Envie um novo problema de teste (no Windows, use `curl.exe`):
```bash
curl -X POST http://localhost:5678/webhook-test/novo-problema -H "Content-Type: application/json" -d '{"titulo":"Ventilador de teto balançando","aparelho":"Ventilador","sintoma":"Balança e faz barulho em velocidade alta","causa":"Pás desalinhadas ou parafusos frouxos","solucao":"Apertar parafusos das pás e do suporte e checar o alinhamento"}'
```
4. Volte ao app e pergunte: *"meu ventilador de teto está balançando e fazendo barulho"*. O problema cadastrado pelo n8n já aparece na busca.

Fluxo do workflow: `Webhook → Normalizar campos → HTTP Request (POST /problemas) → embedding → ChromaDB`.

> Se o n8n rodar em Docker, a URL `http://host.docker.internal:8000/problemas` do workflow já aponta para a API na máquina local.
