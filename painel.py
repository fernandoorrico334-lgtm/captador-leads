import streamlit as st
import pandas as pd

from scraper import processar_url
from maps_scraper import buscar_empresas_web


def formatar_telefone(numero):
    numero = "".join(filter(str.isdigit, str(numero)))

    if numero.startswith("55") and len(numero) in (12, 13):
        numero = numero[2:]

    if len(numero) == 11:
        return f"({numero[:2]}) {numero[2:7]}-{numero[7:]}"
    if len(numero) == 10:
        return f"({numero[:2]}) {numero[2:6]}-{numero[6:]}"

    return numero


def gerar_whatsapp(numero):
    if not numero:
        return ""

    num = "".join(filter(str.isdigit, str(numero)))
    if not num:
        return ""

    return f"https://wa.me/{num}"


def score_lead(row):
    score = 0

    if row.get("site"):
        score += 40
    if row.get("telefone"):
        score += 40

    site = str(row.get("site", "")).lower()
    if "instagram" in site:
        score += 20

    return score


def limpar_strings_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].apply(
                lambda x: x.strip() if isinstance(x, str) else x
            )
    return df


if "urls_encontradas" not in st.session_state:
    st.session_state["urls_encontradas"] = ""

st.set_page_config(
    page_title="Lead Hunter PRO",
    page_icon="🚀",
    layout="wide"
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        .main-title {
            font-size: 2.3rem;
            font-weight: 800;
            margin-bottom: 0.2rem;
        }

        .sub-title {
            color: #9ca3af;
            margin-bottom: 1.5rem;
        }

        .section-card {
            background: rgba(255,255,255,0.02);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 18px;
            padding: 20px;
            margin-bottom: 18px;
        }

        .metric-label {
            color: #9ca3af;
            font-size: 0.95rem;
        }

        .metric-value {
            font-size: 1.6rem;
            font-weight: 700;
        }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown('<div class="main-title">Lead Hunter PRO</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Busca empresas automaticamente, organiza contatos e gera leads prontos para prospecção.</div>',
    unsafe_allow_html=True
)

# =========================
# BUSCA AUTOMÁTICA
# =========================
st.markdown('<div class="section-card">', unsafe_allow_html=True)
st.subheader("Buscar empresas automaticamente")

consulta = st.text_input(
    "Busque por nicho e cidade",
    placeholder="Ex.: salões de beleza em Goiânia"
)

limite_busca = st.number_input(
    "Quantidade máxima de empresas",
    min_value=1,
    max_value=50,
    value=10
)

buscar_empresas = st.button("Buscar empresas", use_container_width=False)

if buscar_empresas and consulta.strip():
    with st.spinner("Buscando empresas..."):
        try:
            empresas = buscar_empresas_web(
                consulta.strip(),
                limite=int(limite_busca)
            )

            if not empresas:
                st.warning("Nenhuma empresa encontrada.")
            else:
                df_empresas = pd.DataFrame(empresas)

                df_empresas["telefone_formatado"] = df_empresas["telefone"].apply(formatar_telefone)
                df_empresas["whatsapp"] = df_empresas["telefone"].apply(gerar_whatsapp)
                df_empresas["score"] = df_empresas.apply(score_lead, axis=1)
                df_empresas["visitar_site"] = df_empresas["site"]
                df_empresas["abrir_whatsapp"] = df_empresas["whatsapp"]

                df_empresas = df_empresas.sort_values(by="score", ascending=False)
                df_empresas = limpar_strings_dataframe(df_empresas)

                st.success(f"{len(df_empresas)} empresas encontradas.")

                st.dataframe(
                    df_empresas,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "empresa_encontrada": st.column_config.TextColumn("Empresa", width="medium"),
                        "site": st.column_config.LinkColumn("Site", display_text="Abrir"),
                        "telefone": st.column_config.TextColumn("Telefone bruto", width="small"),
                        "telefone_formatado": st.column_config.TextColumn("Telefone", width="small"),
                        "endereco": st.column_config.TextColumn("Endereço", width="large"),
                        "whatsapp": st.column_config.LinkColumn("WhatsApp", display_text="Abrir"),
                        "visitar_site": st.column_config.LinkColumn("Visitar site", display_text="Visitar site"),
                        "abrir_whatsapp": st.column_config.LinkColumn("Botão WhatsApp", display_text="Chamar no WhatsApp"),
                        "score": st.column_config.NumberColumn("Score", width="small"),
                    }
                )

                urls_encontradas = [
                    site for site in df_empresas["site"].tolist()
                    if site and str(site).startswith("http")
                ]

                st.info(f"{len(urls_encontradas)} URLs prontas para análise")
                st.session_state["urls_encontradas"] = "\n".join(urls_encontradas)

                csv_empresas = df_empresas.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Baixar empresas encontradas",
                    data=csv_empresas,
                    file_name="empresas_maps.csv",
                    mime="text/csv"
                )

        except Exception as e:
            st.error(f"Erro ao buscar empresas: {e}")

st.markdown('</div>', unsafe_allow_html=True)

# =========================
# ANALISAR URLS
# =========================
st.markdown('<div class="section-card">', unsafe_allow_html=True)
st.subheader("Analisar URLs")

urls_input = st.text_area(
    "URLs",
    value=st.session_state.get("urls_encontradas", ""),
    placeholder="https://site1.com\nhttps://site2.com\nhttps://site3.com",
    height=180
)

col1, col2 = st.columns(2)

with col1:
    iniciar = st.button("Analisar", use_container_width=True)

with col2:
    limpar = st.button("Limpar", use_container_width=True)

if limpar:
    st.session_state["urls_encontradas"] = ""
    st.rerun()

if iniciar and urls_input.strip():
    urls = [u.strip() for u in urls_input.split("\n") if u.strip()]

    st.info(f"Processando {len(urls)} URLs...")

    resultados = []
    progress = st.progress(0)

    for i, url in enumerate(urls):
        try:
            resultado = processar_url(url)
            resultados.append(resultado)
        except Exception as e:
            resultados.append(
                {
                    "empresa": "Erro",
                    "url": url,
                    "pagina_analisada": url,
                    "emails": [],
                    "telefones": [],
                    "whatsapps": [],
                    "instagrams": [],
                    "facebooks": [],
                    "score": 0,
                    "status": f"ERRO: {e}",
                }
            )

        progress.progress((i + 1) / len(urls))

    st.success("Processamento concluído.")

    df = pd.DataFrame(resultados)

    linhas_expandidas = []

    for _, row in df.iterrows():
        emails = row.get("emails", []) or [""]
        telefones = row.get("telefones", []) or [""]
        whatsapps = row.get("whatsapps", []) or [""]
        instagrams = row.get("instagrams", []) or [""]
        facebooks = row.get("facebooks", []) or [""]

        max_len = max(
            len(emails),
            len(telefones),
            len(whatsapps),
            len(instagrams),
            len(facebooks),
        )

        for i in range(max_len):
            linhas_expandidas.append(
                {
                    "empresa": row.get("empresa", ""),
                    "url": row.get("url", ""),
                    "pagina_analisada": row.get("pagina_analisada", ""),
                    "email": emails[i] if i < len(emails) and emails[i] else "",
                    "telefone": formatar_telefone(telefones[i]) if i < len(telefones) and telefones[i] else "",
                    "whatsapp": whatsapps[i] if i < len(whatsapps) and whatsapps[i] else "",
                    "instagram": instagrams[i] if i < len(instagrams) and instagrams[i] else "",
                    "facebook": facebooks[i] if i < len(facebooks) and facebooks[i] else "",
                    "score": row.get("score", 0),
                    "status": row.get("status", ""),
                }
            )

    df_final = pd.DataFrame(linhas_expandidas)
    df_final = df_final.drop_duplicates()
    df_final = df_final.sort_values(by="score", ascending=False)
    df_final = limpar_strings_dataframe(df_final)

    st.dataframe(
        df_final,
        use_container_width=True,
        hide_index=True,
        column_config={
            "url": st.column_config.LinkColumn("URL", display_text="Abrir"),
            "pagina_analisada": st.column_config.LinkColumn("Página analisada", display_text="Abrir"),
            "whatsapp": st.column_config.LinkColumn("WhatsApp", display_text="Abrir"),
            "instagram": st.column_config.LinkColumn("Instagram", display_text="Abrir"),
            "facebook": st.column_config.LinkColumn("Facebook", display_text="Abrir"),
            "score": st.column_config.NumberColumn("Score"),
        }
    )

    csv = df_final.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Baixar CSV",
        data=csv,
        file_name="leads.csv",
        mime="text/csv",
    )

    st.markdown("### Resumo")

    total = len(df)
    com_contato = df[df["score"] > 0].shape[0]
    sem_contato = total - com_contato

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="metric-label">Total</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="metric-value">{total}</div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="metric-label">Com contato</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="metric-value">{com_contato}</div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="metric-label">Sem contato</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="metric-value">{sem_contato}</div>', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)