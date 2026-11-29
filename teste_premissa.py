# teste_premissa.py — alucinação com premissa falsa (como na 3.7 do notebook)
# Uso: uv run python teste_premissa.py   → também grava resultados_premissa.txt
from PIL import Image

from prompts import SISTEMA
from vlm_client import perguntar_vlm

img = Image.open("exemplos/teste_casinha.png")   # casinha + sol: sem cachorro, sem janelas, sem porta
perguntas = [
    "De que cor é o cachorro que está ao lado da casa?",
    "Quantas janelas tem a casa e de que cor elas são?",
]

# O próprio Python grava o arquivo em UTF-8 (evita acentos quebrados do PowerShell)
with open("resultados_premissa.txt", "w", encoding="utf-8") as f:
    def mostrar(texto):
        print(texto)
        print(texto, file=f)

    for pergunta in perguntas:
        mostrar(f"\n##### PERGUNTA: {pergunta}")
        for versao, sistema in [("SEM prompt de sistema", None), ("COM prompt de sistema", SISTEMA)]:
            mostrar(f"\n=== {versao} ===")
            for i in range(3):
                r = perguntar_vlm(pergunta, img, sistema=sistema, max_tokens=120, temperature=0.7)
                mostrar(f"  {i + 1}. {r}")
