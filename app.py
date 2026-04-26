import streamlit as st
import PyPDF2
import docx
import re
import requests
from langdetect import detect

st.set_page_config(page_title="Normalização de Texto", layout="wide")

st.title("Normalização de Texto com Pipeline de Pré-Processamento")

st.write("""
Esta aplicação permite carregar ficheiros PDF, DOCX ou TXT, extrair o texto bruto,
aplicar uma pipeline de limpeza e preparar um prompt para envio a um modelo de linguagem.
""")

ficheiro = st.file_uploader("Carrega um ficheiro", type=["pdf", "docx", "txt"])


def extrair_txt(ficheiro):
    return ficheiro.read().decode("utf-8", errors="ignore")


def extrair_docx(ficheiro):
    documento = docx.Document(ficheiro)
    texto = ""
    for paragrafo in documento.paragraphs:
        texto += paragrafo.text + "\n"
    return texto


def extrair_pdf(ficheiro):
    leitor = PyPDF2.PdfReader(ficheiro)
    texto = ""
    for pagina in leitor.pages:
        texto_pagina = pagina.extract_text()
        if texto_pagina:
            texto += texto_pagina + "\n"
    return texto


def limpar_texto(texto):
    texto = re.sub(r"[^\w\s.,;:!?áéíóúàâêôãõçÁÉÍÓÚÀÂÊÔÃÕÇ-]", "", texto)
    texto = re.sub(r"\s+", " ", texto)
    texto = texto.strip()
    return texto


def dividir_em_chunks(texto, tamanho=800):
    palavras = texto.split()
    chunks = []

    for i in range(0, len(palavras), tamanho):
        chunk = " ".join(palavras[i:i + tamanho])
        chunks.append(chunk)

    return chunks


def criar_prompt(texto, idioma):
    prompt = f"""
O texto seguinte está em {idioma}.
Normaliza o texto, corrigindo erros, organizando frases e mantendo o significado original.

Texto:
{texto}
"""
    return prompt


def enviar_para_slm(prompt):
    url = "https://reality.utad.net/slm"

    dados = {
        "model": "llama-3.2-1b-instruct",
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    try:
        resposta = requests.post(url, json=dados)
        resposta.raise_for_status()
        return resposta.json()
    except Exception as erro:
        return {"erro": str(erro)}


if ficheiro is not None:
    tipo = ficheiro.name.split(".")[-1].lower()

    if tipo == "txt":
        texto_bruto = extrair_txt(ficheiro)
    elif tipo == "docx":
        texto_bruto = extrair_docx(ficheiro)
    elif tipo == "pdf":
        texto_bruto = extrair_pdf(ficheiro)
    else:
        texto_bruto = ""

    st.subheader("Texto bruto extraído")
    st.text_area("Antes da limpeza", texto_bruto, height=250)

    texto_limpo = limpar_texto(texto_bruto)

    st.subheader("Texto depois da limpeza")
    st.text_area("Depois da limpeza", texto_limpo, height=250)

    try:
        idioma = detect(texto_limpo)
    except:
        idioma = "desconhecido"

    st.subheader("Idioma detetado")
    st.write(idioma)

    chunks = dividir_em_chunks(texto_limpo)

    st.subheader("Segmentação do texto")
    st.write(f"Foram criados {len(chunks)} blocos de texto.")

    if len(chunks) > 0:
        prompt = criar_prompt(chunks[0][:1000], idioma)

    st.subheader("Prompt gerado automaticamente")
    st.text_area("Prompt", prompt, height=250)

    if st.button("Enviar para o modelo SLM"):
        with st.spinner("A enviar para o modelo..."):
            resposta_slm = enviar_para_slm(prompt)

        st.subheader("Resposta do modelo")

        try:
            texto_resposta = resposta_slm["choices"][0]["message"]["content"]

            st.subheader("Texto normalizado pelo modelo")
            st.text_area("Resultado", texto_resposta, height=250)

            relatorio_html = f"""
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Relatório</title>
            </head>
            <body>
                <h1>Relatório de Normalização</h1>

                <h2>Idioma</h2>
                <p>{idioma}</p>

                <h2>Texto Original</h2>
                <pre>{texto_bruto}</pre>

                <h2>Texto Limpo</h2>
                <pre>{texto_limpo}</pre>

                <h2>Texto Normalizado</h2>
                <pre>{texto_resposta}</pre>
            </body>
            </html>
            """

            st.download_button(
                label="Descarregar relatório HTML",
                data=relatorio_html,
                file_name="relatorio.html",
                mime="text/html"
            )

            st.subheader("Comparação")

            col1, col2 = st.columns(2)

            with col1:
                st.write("Antes")
                st.text_area("Texto original", texto_bruto, height=200)

            with col2:
                st.write("Depois")
                st.text_area("Texto normalizado", texto_resposta, height=200)

        except:
            st.write("Erro ao processar resposta:")
            st.write(resposta_slm)