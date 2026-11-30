# vlm_client.py — conversa com o VLM do Groq (funções adaptadas do notebook Aula 09)
# Modelo do notebook; dá para trocar pelo .env (VISION_MODEL=...) sem mexer no código
import base64
import io
import json
import os
import re
import time

import groq
from dotenv import load_dotenv
from groq import Groq
from PIL import Image, ImageOps

# ---------- Configuração ----------
load_dotenv()  # lê o arquivo .env e coloca GROQ_API_KEY nas variáveis de ambiente
API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    raise RuntimeError("GROQ_API_KEY não encontrada: crie o arquivo .env (veja o .env.example).")

client = Groq(api_key=API_KEY)
# Modelo do notebook; dá para trocar pelo .env (ex.: VISION_MODEL=qwen/qwen3.6-27b) sem mexer no código
VISION_MODEL = os.getenv("VISION_MODEL", "qwen/qwen3.8-27b")

ULTIMO_USO = None                   # guarda o consumo de tokens da última chamada
USAR_PARAMS_RACIOCINIO = True       # vira False sozinho se o modelo não aceitar esses parâmetros


# ---------- Pré-processamento ----------
def img_para_data_url(img, lado_max=1024, qualidade=90):
    """Reduz a imagem para no máximo 1024 px e a converte em texto base64 (formato aceito pela API)."""
    im = ImageOps.exif_transpose(img).convert("RGB")  # gira conforme o EXIF do celular
    im.thumbnail((lado_max, lado_max))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=qualidade)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


# ---------- Chamada ao VLM ----------
def perguntar_vlm(prompt, imagens=(), sistema=None, json_mode=False,
                  max_tokens=600, temperature=0.2, tentativas=5):
    """Envia texto + imagens (0 a 3) ao VLM e devolve a resposta em texto."""
    global ULTIMO_USO, USAR_PARAMS_RACIOCINIO
    if isinstance(imagens, Image.Image):
        imagens = [imagens]

    # Mensagem no formato chat: uma parte de texto + uma parte por imagem
    conteudo = [{"type": "text", "text": prompt}]
    conteudo += [{"type": "image_url", "image_url": {"url": img_para_data_url(im)}} for im in imagens]
    mensagens = ([{"role": "system", "content": sistema}] if sistema else []) + \
                [{"role": "user", "content": conteudo}]

    kwargs = dict(model=VISION_MODEL, messages=mensagens, max_tokens=max_tokens, temperature=temperature)
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}  # obriga a resposta a ser JSON

    for t in range(tentativas):
        # Desliga o "pensamento" do modelo: resposta mais rápida e com menos tokens
        extras = dict(reasoning_effort="none", reasoning_format="hidden") if USAR_PARAMS_RACIOCINIO else {}
        try:
            resp = client.chat.completions.create(**kwargs, **extras)
            break
        except groq.BadRequestError as e:
            if extras and "reasoning" in str(e).lower():  # modelo não aceita esses parâmetros
                USAR_PARAMS_RACIOCINIO = False
                continue
            raise
        except groq.RateLimitError as e:
            # O Groq informa no cabeçalho "retry-after" quantos segundos faltam
            espera = int(float(e.response.headers.get("retry-after", 20 * (t + 1))))
            if espera > 120:  # limite diário: esperar aqui não adianta
                raise RuntimeError(f"Limite de uso do Groq atingido. Tente de novo em ~{espera // 60 + 1} min. "
                                   f"Detalhe: {e}") from e
            print(f"  (limite de taxa: aguardando {espera}s...)\n  Mensagem do Groq: {e}")
            time.sleep(espera)
    else:
        raise RuntimeError("Não foi possível obter resposta após várias tentativas (limite de taxa).")

    ULTIMO_USO = resp.usage
    texto = resp.choices[0].message.content or ""
    return re.sub(r"<think>.*?</think>", "", texto, flags=re.S).strip()  # remove raciocínio, se vier


# ---------- Validação ----------
def extrair_json(texto):
    """Lê o JSON mesmo se vier dentro de ```json ... ```."""
    texto = re.sub(r"^```(?:json)?|```$", "", texto.strip(), flags=re.M).strip()
    inicio, fim = texto.find("{"), texto.rfind("}")
    return json.loads(texto[inicio:fim + 1])


# ---------- Autoteste: uv run python vlm_client.py ----------
if __name__ == "__main__":
    from PIL import ImageDraw

    # 1) O modelo existe na sua conta?
    ids = sorted(m.id for m in client.models.list().data)
    print(f"Modelo {VISION_MODEL} disponível na conta? {VISION_MODEL in ids}")

    # 2) Desenha uma "casinha com sol" para testar sem precisar de arquivo
    img = Image.new("RGB", (400, 300), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([120, 140, 280, 260], outline="black", width=4)           # paredes
    d.polygon([(110, 140), (200, 70), (290, 140)], outline="red", width=4)  # telhado
    d.rectangle([180, 200, 220, 260], outline="brown", width=4)           # porta
    d.ellipse([320, 20, 380, 80], fill="yellow", outline="orange")         # sol

    # 3) Pergunta ao VLM
    resposta = perguntar_vlm("O que está desenhado nesta imagem? Responda em uma frase.", img, max_tokens=100)
    print("Resposta do VLM:", resposta)
    print("Tokens de entrada (texto + imagem):", ULTIMO_USO.prompt_tokens)
