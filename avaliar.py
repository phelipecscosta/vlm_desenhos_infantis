# avaliar.py — roda o prompt em todos os desenhos e compara com o gabarito anotado à mão
# Uso: uv run python avaliar.py
from pathlib import Path

import pandas as pd
from PIL import Image
import sys

from prompts import PROMPT, SISTEMA, validar
from vlm_client import VISION_MODEL, extrair_json, perguntar_vlm

PASTA = Path("exemplos")
CAMPOS = ["tema_principal", "cenario", "periodo", "qtd_pessoas"]   # campos que entram na acurácia

# sep=None detecta sozinho se o CSV usa vírgula ou ponto e vírgula (Excel em português usa ";")
# utf-8-sig aceita arquivos com ou sem BOM; dtype=str lê tudo como texto, para comparar igual
gabarito = pd.read_csv(PASTA / "gabarito.csv", sep=None, engine="python", encoding="utf-8-sig", dtype=str)
print(f"Modelo: {VISION_MODEL}")

# --so-falhas: reprocessa só os desenhos que ficaram sem resposta na última rodada
SO_FALHAS = "--so-falhas" in sys.argv
if SO_FALHAS:
    anterior = pd.read_csv("avaliacao.csv", encoding="utf-8-sig")
    falhas = set(anterior.loc[anterior["vlm"].isna(), "arquivo"])
    gabarito = gabarito[gabarito["arquivo"].str.strip().isin(falhas)]
    print("Reprocessando só:", sorted(falhas))

linhas = []
for _, g in gabarito.iterrows():
    arquivo = g["arquivo"].strip()
    print(f"Analisando {arquivo}...")
    try:
        img = Image.open(PASTA / arquivo)
        dados, problemas = validar(extrair_json(perguntar_vlm(PROMPT, img, sistema=SISTEMA, json_mode=True, max_tokens=300)))
    except Exception as e:  # imagem ausente, JSON quebrado, erro da API: registra e segue
        dados, problemas = {}, [f"ERRO: {str(e).split(' Detalhe:')[0]}"]  # sem detalhes técnicos da conta

    # Uma linha por (desenho, campo): é o formato da tabela "Esperado × VLM × Acertou?"
    for campo in CAMPOS:
        esperado = str(g[campo]).strip().lower()
        vlm = "" if dados.get(campo) is None else str(dados[campo]).strip().lower()
        linhas.append({
            "arquivo": arquivo,"modelo": VISION_MODEL, "dificuldade": g.get("dificuldade", ""), "campo": campo, "esperado": esperado, "vlm": vlm,
            "acertou": esperado == vlm,
            "fala_crianca": g.get("fala_crianca", ""), "palpite": dados.get("palpite", ""),
            "confianca": dados.get("confianca", ""), "problemas": "; ".join(problemas),
        })

df = pd.DataFrame(linhas)
if SO_FALHAS:  # junta as respostas novas com as que já estavam certas
    df = pd.concat([anterior[~anterior["arquivo"].isin(falhas)], df], ignore_index=True)
df.to_csv("avaliacao.csv", index=False, encoding="utf-8-sig")   # utf-8-sig: abre certo no Excel

# Resumo: acurácia por campo = acertos ÷ nº de desenhos
print("\nAcurácia por campo:")
print(df.groupby("campo")["acertou"].mean().map("{:.0%}".format).to_string())
print(f"\nAcurácia geral: {df['acertou'].mean():.0%}  |  desenhos: {df['arquivo'].nunique()}")
print("\nAcurácia por dificuldade:")
print(df.groupby("dificuldade")["acertou"].mean().map("{:.0%}".format).to_string())
print("Detalhes salvos em avaliacao.csv")
