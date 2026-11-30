# semear_cache.py — transforma os resultados já obtidos (avaliacao.csv) em respostas salvas do app
# Uso: uv run python semear_cache.py   (não chama a API: 0 tokens)
import hashlib
import json
from pathlib import Path

import pandas as pd

PASTA_CACHE = Path("cache_respostas")
PASTA_CACHE.mkdir(exist_ok=True)
df = pd.read_csv("avaliacao.csv", encoding="utf-8-sig")

for arquivo, g in df.groupby("arquivo"):
    if g["vlm"].isna().all():                      # desenho que ficou sem resposta (ex.: memes)
        print(f"sem resposta salva, pulando: {arquivo}")
        continue
    campos = dict(zip(g["campo"], g["vlm"]))
    dados = {
        "palpite": g["palpite"].iloc[0],
        "tema_principal": campos["tema_principal"],
        "cenario": campos["cenario"],
        "periodo": campos["periodo"],
        "qtd_pessoas": int(float(campos["qtd_pessoas"])),
        "elementos": [],                             # não foi guardado no avaliacao.csv
        "confianca": g["confianca"].iloc[0],
    }
    chave = hashlib.sha256((Path("exemplos") / arquivo).read_bytes()).hexdigest()
    (PASTA_CACHE / f"{chave}.json").write_text(
        json.dumps({"dados": dados, "problemas": []}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"salvo: {arquivo}")
