import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import rag

st.set_page_config(page_title="CasaFácil", page_icon=":material/home:", layout="wide")
TEAL, LAV, MINT, ROSE = "#0f5c70", "#b9bfe8", "#b7dccf", "#d9a5a5"
DIF = {"Fácil": MINT, "Médio": LAV, "Chame técnico": ROSE}
EXEMPLOS = {"Ar-condicionado": "Meu ar parou de esfriar e só sopra vento morno",
            "Máquina de lavar": "A roupa sai da máquina molhada e ela fica pulando",
            "Chuveiro": "A água do chuveiro está só morna",
            "Mau cheiro": "Tem um cheiro azedo na máquina de lavar",
            "Internet": "A internet fica travando só à noite"}
MENU = [("Visão geral", ":material/dashboard:"), ("Perguntar", ":material/forum:"),
        ("Base de problemas", ":material/database:")]
OUTROS = [("Como funciona", ":material/help:"), ("Status da IA", ":material/monitor_heart:")]

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html,body,.stApp,[class*="css"]{font-family:'Inter',sans-serif}
.block-container{padding-top:1.8rem;max-width:1280px}
header[data-testid=stHeader]{background:transparent}
[data-testid=stSidebar]{border-right:1px solid #e5e9ee}
.brand{display:flex;align-items:center;gap:10px;font-size:1.15rem;font-weight:700;color:#111827;margin:-1.2rem 0 2.2rem;padding-bottom:1.1rem;border-bottom:1px solid #e5e9ee}
.sec{font-size:.65rem;letter-spacing:.09em;color:#9ca3af;font-weight:600;margin:1.2rem 0 .4rem .3rem}
[data-testid=stSidebar] .stButton>button{width:100%;justify-content:flex-start;border:0;box-shadow:none;
 background:transparent;color:#374151;font-weight:500;font-size:.88rem;padding:.55rem .8rem;border-radius:8px}
[data-testid=stSidebar] .stButton>button:hover{background:#e9eef2;color:#111827}
[data-testid=stSidebar] .stButton>button[kind=primary],[data-testid=stSidebar] button[data-testid=stBaseButton-primary]{background:#0f5c70;color:#fff}
.hello h1{font-size:1.45rem;font-weight:600;margin:0;color:#111827;padding:0}
.hello p{color:#6b7280;margin:.15rem 0 1.1rem;font-size:.85rem}
.ct{font-size:.7rem;letter-spacing:.08em;color:#6b7280;font-weight:600;text-transform:uppercase;margin-bottom:.5rem}
[data-testid=stVerticalBlockBorderWrapper]{border-color:#e5e9ee!important;border-radius:12px!important;background:#fff}
.kv{font-size:1.75rem;font-weight:600;color:#111827;line-height:1.2}
.ks{font-size:.75rem;color:#9ca3af}
.mini{height:8px;width:90px;border-radius:5px;background:#e8edf1;float:right;margin-top:-18px}
.mini div{height:8px;border-radius:5px;background:#b7dccf}
.case{border:1px solid #e5e9ee;border-radius:10px;padding:12px 14px;margin-bottom:10px;background:#fff}
.case b{color:#111827;font-size:.9rem}.t{color:#6b7280;font-size:.8rem}
.bar{height:6px;border-radius:5px;background:#e8edf1;margin:8px 0 3px}.bar div{height:6px;border-radius:5px;background:#0f5c70}
.pill{padding:2px 10px;border-radius:99px;font-size:.7rem;font-weight:600;color:#1f2937;float:right}
.step{font-size:.75rem;font-weight:700;color:#0f5c70}
.promo{background:#f3f8f9;border-radius:10px;padding:14px 16px}
.promo b{font-size:.92rem;color:#111827}.promo p{font-size:.78rem;color:#6b7280;margin:.4rem 0 0}
div[data-testid=stMain] .stButton>button{border-radius:8px;font-weight:500;font-size:.85rem}
.st-key-chips button{width:100%;justify-content:flex-start;text-align:left;background:#f5f7f9;border:1px solid #e5e9ee;
 color:#374151;font-weight:400;font-size:.82rem;padding:.5rem .8rem;margin-bottom:.15rem}
.st-key-chips button:hover{border-color:#0f5c70;color:#0f5c70;background:#f3f8f9}
.how b{font-size:.95rem;color:#111827}.how p{font-size:.8rem;color:#6b7280;margin:.35rem 0 1rem}
.stp{display:flex;align-items:center;gap:10px;font-size:.85rem;color:#374151;padding:.55rem 0;border-top:1px solid #eef1f4}
.stp span{width:22px;height:22px;border-radius:50%;background:#e3f1ee;color:#0f5c70;font-size:.72rem;font-weight:700;
 display:inline-flex;align-items:center;justify-content:center;flex:none}
.st-key-promo{margin-top:.8rem}.st-key-promo button{width:100%}
[data-stale="true"]{transition:none!important}
[data-testid="stAppDeployButton"]{display:none}
</style>""", unsafe_allow_html=True)


def card(title, h=None):
    c = st.container(border=True, height=h) if h else st.container(border=True)
    c.markdown(f'<div class="ct">{title}</div>', unsafe_allow_html=True)
    return c


def kpi(col, label, value, sub="", pct=None):
    bar = f'<div class="mini"><div style="width:{pct}%"></div></div>' if pct is not None else ""
    with col:
        c = card(label)
        c.markdown(f'<div class="kv">{value}</div><div class="ks">{sub}</div>{bar}', unsafe_allow_html=True)


def style(fig, h=280):
    fig.update_layout(template="plotly_white", height=h, margin=dict(l=5, r=5, t=10, b=5),
                      legend_title_text="", font=dict(family="Inter", size=12, color="#374151"),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def goto(p):
    st.session_state.page = p


st.session_state.setdefault("page", "Visão geral")
st.session_state.setdefault("hist", [])
page = st.session_state.page

with st.sidebar:
    st.markdown('<div class="brand"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#0f5c70" '
                'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5V20a1 '
                '1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>CasaFácil</div>'
                '<div class="sec">MENU PRINCIPAL</div>', unsafe_allow_html=True)
    for nome, ic in MENU:
        st.button(nome, icon=ic, key="m_" + nome, on_click=goto, args=(nome,),
                  type="primary" if page == nome else "secondary")
    st.markdown('<div class="sec">OUTROS</div>', unsafe_allow_html=True)
    for nome, ic in OUTROS:
        st.button(nome, icon=ic, key="m_" + nome, on_click=goto, args=(nome,),
                  type="primary" if page == nome else "secondary")
    st.markdown('<div class="sec">BANCO VETORIAL</div>', unsafe_allow_html=True)
    st.caption(f"ChromaDB · {rag.col.count()} registros · modelo {rag.LLM_MODEL}")

st.markdown('<div class="hello"><h1>Olá, vamos resolver o problema de casa? 👋</h1>'
            '<p>Assistente de manutenção doméstica com busca semântica e RAG</p></div>', unsafe_allow_html=True)


_pg = st.container(key="pg_" + page)
_pg.__enter__()

# ---------------- páginas que não dependem da base ----------------
if page == "Como funciona":
    cols = st.columns(4)
    passos = [("1. Embedding", "O relato é transformado em um vetor numérico que representa seu significado."),
              ("2. Busca vetorial", "O ChromaDB compara o vetor com os problemas cadastrados (similaridade de cosseno)."),
              ("3. Contexto", "Os casos mais próximos (top-k) são inseridos no prompt como contexto."),
              ("4. Geração", "O modelo gera a resposta usando apenas os casos recuperados e cita as fontes.")]
    for c, (t, d) in zip(cols, passos):
        with c:
            cc = card(t); cc.write(d)
    c = card("Tecnologias")
    c.write("Python · ChromaDB · Gemini (embeddings e texto) · Streamlit · Plotly · FastAPI · n8n")
    st.stop()

if page == "Status da IA":
    c = card("Teste de conexão com a IA")
    c.write("Testa o embedding e cada modelo de texto disponível na sua chave, e permite escolher qual usar.")
    if c.button("Executar teste", type="primary"):
        t0 = time.time()
        try:
            n = len(rag.embed("teste", "RETRIEVAL_QUERY")); st.success(f"Embedding: funcionando ({time.time()-t0:.1f} s, {n} dimensões)")
        except Exception as e:
            st.error("Embedding: falhou"); st.code(str(e))
        with st.spinner("Testando modelos de texto..."):
            st.session_state.testes = rag.testar_modelos()
    T = st.session_state.get("testes")
    if T:
        st.dataframe(pd.DataFrame([(m, "Funciona" if ok else "Falhou", msg) for m, ok, msg in T],
                                  columns=["Modelo", "Situação", "Detalhe"]), hide_index=True)
        oks = [m for m, ok, _ in T if ok]
        if oks:
            esc = st.selectbox("Modelo para usar nas respostas", oks)
            if st.button("Usar este modelo"):
                rag.usar_modelo(esc); st.success(f"Modelo definido: {esc}")
        else:
            st.warning("Nenhum modelo respondeu. A cota gratuita pode ter acabado: aguarde alguns minutos, "
                       "veja o uso em aistudio.google.com ou crie uma chave em um projeto novo.")
    st.stop()

if rag.col.count() == 0:
    c = card("Base vazia")
    c.write("Carregue os problemas de exemplo para começar.")
    if c.button("Carregar problemas de exemplo", type="primary"):
        with st.spinner("Gerando embeddings..."):
            rag.seed()
        st.rerun()
    st.stop()

meta, E = rag.all_problems()
df = pd.DataFrame(meta)

# ---------------- VISÃO GERAL ----------------
if page == "Visão geral":
    f = st.columns([2, 2, 4, 1.3])
    ap = f[0].multiselect("a", sorted(df.aparelho.unique()), placeholder="Todos os aparelhos", label_visibility="collapsed")
    dfl = f[1].multiselect("d", list(DIF), placeholder="Todas as dificuldades", label_visibility="collapsed")
    f[3].button("Novo problema", type="primary", on_click=goto, args=("Base de problemas",))
    d = df[df.aparelho.isin(ap)] if ap else df
    d = d[d.dificuldade.isin(dfl)] if dfl else d
    if d.empty:
        st.warning("Nenhum problema para os filtros escolhidos."); st.stop()
    pf = (d.dificuldade == "Fácil").mean() * 100
    k = st.columns(3)
    kpi(k[0], "Problemas catalogados", len(d), f"{d.aparelho.nunique()} aparelhos", 100)
    kpi(k[1], "Resolve sozinho", f"{pf:.0f}%", f"{(d.dificuldade == 'Fácil').sum()} de {len(d)} problemas", pf)
    kpi(k[2], "Custo médio estimado", f"R$ {d.custo.mean():.0f}", f"máximo R$ {d.custo.max()}", min(d.custo.mean() / max(df.custo.max(), 1) * 100, 100))
    H = 330
    a, b, c = st.columns(3)
    cnt = d.dificuldade.value_counts().reindex(list(DIF), fill_value=0)
    fig = go.Figure(go.Scatter(x=[0, 1.2, 2.4], y=[0, 0, 0], mode="markers+text", text=[str(v) for v in cnt],
                               textfont=dict(size=15, color="#111827"), hoverinfo="skip",
                               marker=dict(size=[35 + 55 * v / max(cnt.max(), 1) for v in cnt], color=list(DIF.values()))))
    fig.add_trace(go.Scatter(x=[0, 1.2, 2.4], y=[-.8] * 3, mode="text", text=list(DIF), hoverinfo="skip",
                             textfont=dict(size=11, color="#6b7280")))
    fig.update_xaxes(visible=False, range=[-.8, 3.2]); fig.update_yaxes(visible=False, range=[-1.2, 1.1])
    fig.update_layout(showlegend=False)
    with a:
        card("Dificuldade dos problemas", H).plotly_chart(style(fig, H - 90), key="g1")
    g = d.groupby(["aparelho", "dificuldade"]).size().reset_index(name="qtd")
    ordem = list(d.aparelho.value_counts().index[::-1])
    fb = px.bar(g, y="aparelho", x="qtd", color="dificuldade", orientation="h",
                color_discrete_map=DIF,
                category_orders={"aparelho": ordem, "dificuldade": list(DIF)})
    fb = style(fb, H - 70)
    fb.update_layout(
        margin=dict(l=5, r=5, t=60, b=5),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    font_size=10, entrywidth=100, tracegroupgap=0),
        bargap=0.35)
    fb.update_xaxes(title=None, dtick=1)
    fb.update_yaxes(title=None, tickfont_size=11)
    with b:
        card("Problemas por aparelho", H).plotly_chart(fb, key="g2")
    with c:
        cc = card("Busca semântica", H)
        cc.markdown("""<div class="how"><b>Pergunte com suas palavras</b>
<p>Encontre casos parecidos na base vetorial e receba um passo a passo gerado pela IA.</p>
<div class="stp"><span>1</span>Descreva o defeito</div>
<div class="stp"><span>2</span>Busca por similaridade</div>
<div class="stp"><span>3</span>Resposta com as fontes</div></div>""", unsafe_allow_html=True)
        with cc.container(key="promo"):
            st.button("Perguntar agora", type="primary", on_click=goto, args=("Perguntar",), key="p1")
    H2 = 450
    a, b = st.columns([3, 2])
    L = st.session_state.get("last")
    P, qp = rag.pca2d(E, L["qe"] if L and L.get("qe") else None)
    dm = df.copy(); dm["x"], dm["y"] = P[:, 0], P[:, 1]
    fm = px.scatter(dm, x="x", y="y", color="aparelho", hover_name="titulo",
                    hover_data={"x": False, "y": False, "dificuldade": True},
                    color_discrete_sequence=[TEAL, LAV, MINT, "#6c8ebf", "#8fbcb0", "#9aa3d6", "#4b8b9b", ROSE])
    fm.update_traces(marker=dict(size=14, line=dict(width=1, color="white")))
    if L and L.get("qe") and qp is not None:
        fm.add_trace(go.Scatter(x=[qp[0]], y=[qp[1]], mode="markers+text", text=["Consulta"], textposition="top center",
                                name="Consulta", marker=dict(symbol="star", size=22, color="#f59e0b")))
        for t in L["tr"]:
            r = dm[dm.titulo == t["titulo"]].iloc[0]
            fm.add_trace(go.Scatter(x=[qp[0], r.x], y=[qp[1], r.y], mode="lines", showlegend=False,
                                    line=dict(color="#f59e0b", dash="dot", width=1.5)))
    fm.update_xaxes(visible=False); fm.update_yaxes(visible=False)
    fm.update_layout(legend=dict(orientation="h", y=-0.08, x=0))
    with a:
        cm = card("Mapa vetorial dos embeddings (projeção 2D)", H2)
        cm.plotly_chart(style(fm, H2 - 90), key="g_map")
    s = d.groupby("aparelho").custo.mean().reset_index().sort_values("custo")
    f1 = px.bar(s, x="custo", y="aparelho", orientation="h", color_discrete_sequence=[TEAL])
    f1.update_xaxes(title="R$ (média)"); f1.update_yaxes(title=None)
    with b:
        card("Custo médio estimado por aparelho", H2).plotly_chart(style(f1, H2 - 90), key="g3")

# ---------------- PERGUNTAR ----------------
elif page == "Perguntar":
    c = card("Descreva o problema")
    with c:
        st.markdown('<div class="t" style="margin-bottom:.4rem">Exemplos para testar (clique para preencher)</div>',
                    unsafe_allow_html=True)
        with st.container(key="chips"):
            cols = st.columns(2)
            for i, txt in enumerate(EXEMPLOS.values()):
                cols[i % 2].button(txt, key=f"ex_{i}", on_click=lambda t=txt: st.session_state.update(q=t))
        q = st.text_area("Relato", key="q", height=80, label_visibility="collapsed",
                         placeholder="Ex.: o ar-condicionado liga, mas o ambiente não esfria")
        x = st.columns([1.5, 1.5, 4, 1.4])
        k = x[0].slider("Casos (top-k)", 1, 5, 3)
        comparar = x[1].toggle("Comparar sem RAG", value=False)
        buscar = x[3].button("Buscar solução", type="primary")
    if buscar and q.strip():
        L = dict(q=q, qe=None, resp=None, tr=[], resp2=None, erro=None, t_emb=0, t_rag=0)
        st.session_state.last = L
        with st.status("Processando consulta...", expanded=True) as stt:
            try:
                stt.write("Etapa 1 de 3: gerando o embedding da consulta")
                t0 = time.time(); L["qe"] = rag.embed(q, "RETRIEVAL_QUERY"); L["t_emb"] = time.time() - t0
                stt.write("Etapa 2 de 3: buscando casos similares no banco vetorial")
                L["tr"] = rag.search(q, k, L["qe"])
                st.session_state.hist.insert(0, (q, L["tr"][0]["titulo"], L["tr"][0]["similaridade"]))
                stt.write("Etapa 3 de 3: gerando a resposta com a IA (pode levar alguns segundos)")
                t0 = time.time()
                try:
                    L["resp"] = rag._gerar(rag.montar_prompt(q, L["tr"])); L["t_rag"] = time.time() - t0
                    if comparar:
                        stt.write("Gerando a resposta sem RAG para comparação")
                        L["resp2"] = rag._gerar(rag.montar_prompt(q, []))
                except Exception as e:
                    L["erro"] = str(e); L["offline"] = True; L["resp"] = rag.resposta_offline(L["tr"])
                stt.update(label="Consulta concluída", state="complete", expanded=False)
            except Exception as e:
                L["erro"] = str(e)
                stt.update(label="A consulta não foi concluída", state="error", expanded=True)
    L = st.session_state.get("last")
    if L:
        if L["erro"]:
            if L.get("offline"):
                st.warning("A IA generativa não respondeu (cota ou indisponibilidade). A resposta abaixo foi montada "
                           "diretamente do caso mais similar recuperado no banco vetorial. Use Status da IA para achar um modelo disponível.")
            else:
                st.error("Não foi possível concluir a consulta.")
            with st.expander("Detalhe técnico"):
                st.code(L["erro"])
        if L["tr"]:
            m = st.columns(3)
            kpi(m[0], "Embedding da consulta", f"{L['t_emb']*1000:.0f} ms", "etapa 1")
            kpi(m[1], "Geração da resposta", f"{L['t_rag']:.1f} s" if L["resp"] and not L.get("offline") else "-", "etapa 3")
            kpi(m[2], "Melhor similaridade", f"{L['tr'][0]['similaridade']:.0%}", L["tr"][0]["titulo"])
            left, right = st.columns([3, 2])
            with left:
                cc = card("Resposta gerada com RAG")
                cc.markdown(L["resp"] if L["resp"] else "_A resposta ainda não foi gerada. Os casos recuperados estão ao lado._")
                if L["resp2"]:
                    with cc.expander("Ver resposta sem RAG (somente o modelo)"):
                        st.markdown(L["resp2"])
            with right:
                cc = card("Casos recuperados do banco vetorial")
                for n, t in enumerate(L["tr"], 1):
                    cc.markdown(f"""<div class="case"><b>[{n}] {t['titulo']}</b>
<span class="pill" style="background:{DIF[t['dificuldade']]}">{t['dificuldade']}</span><br>
<span class="t">{t['aparelho']} · custo estimado R$ {t['custo']}</span>
<div class="bar"><div style="width:{max(t['similaridade'], 0)*100:.0f}%"></div></div>
<span class="t">similaridade {t['similaridade']:.1%}</span><br>
<span class="t"><b>Causa:</b> {t['causa']}<br><b>Solução:</b> {t['solucao']}</span></div>""", unsafe_allow_html=True)
    if st.session_state.hist:
        with st.expander("Histórico de consultas"):
            st.dataframe(pd.DataFrame(st.session_state.hist, columns=["Consulta", "Melhor caso", "Similaridade"]), hide_index=True)

# ---------------- BASE ----------------
else:
    c = card("Problemas cadastrados")
    with c:
        f = st.columns(3)
        ap = f[0].multiselect("Aparelho", sorted(df.aparelho.unique()))
        dfc = f[1].multiselect("Dificuldade", list(DIF))
        tx = f[2].text_input("Filtro por texto")
        v = df.copy()
        if ap: v = v[v.aparelho.isin(ap)]
        if dfc: v = v[v.dificuldade.isin(dfc)]
        if tx: v = v[v.apply(lambda r: tx.lower() in " ".join(map(str, r.values)).lower(), axis=1)]
        st.dataframe(v[["aparelho", "titulo", "dificuldade", "custo", "causa", "solucao"]], hide_index=True)
    c = card("Cadastrar novo problema")
    with c.form("novo", clear_on_submit=True):
        a, b, cc = st.columns(3)
        t = a.text_input("Título"); apar = b.text_input("Aparelho"); dif = cc.selectbox("Dificuldade", list(DIF))
        cu = a.number_input("Custo estimado (R$)", 0, 10000, 50)
        sint = st.text_area("Sintoma"); ca = st.text_area("Causa"); so = st.text_area("Solução")
        if st.form_submit_button("Salvar e gerar embedding", type="primary") and t and sint:
            rag.add_problem(dict(titulo=t, aparelho=apar, dificuldade=dif, custo=cu, sintoma=sint, causa=ca, solucao=so))
            st.success("Problema indexado no banco vetorial."); time.sleep(.8); st.rerun()