# app.py — jogo "Sou um robô que tenta adivinhar o seu desenho" (interface Streamlit)
# Uso: uv run streamlit run app.py
import hashlib
import io
import json
from pathlib import Path

import groq
import streamlit as st
from PIL import Image, UnidentifiedImageError

st.set_page_config(page_title="Adivinha o Desenho", page_icon="🎨")

# Se faltar a chave, mostra um erro claro em vez de uma tela de erro do Python
try:
    from vlm_client import extrair_json, perguntar_vlm
except RuntimeError as e:
    st.error(f"⚠️ {e}")
    st.stop()
from prompts import PROMPT, SISTEMA, validar

# ---------- Cache em disco: a mesma foto nunca é enviada duas vezes ----------
PASTA_CACHE = Path("cache_respostas")
PASTA_CACHE.mkdir(exist_ok=True)


def analisar(imagem_bytes):
    """Devolve (dados, problemas, veio_do_cache). Foto já vista: lê do disco, sem gastar tokens."""
    chave = hashlib.sha256(imagem_bytes).hexdigest()          # "impressão digital" da foto
    arquivo = PASTA_CACHE / f"{chave}.json"
    if arquivo.exists():
        salvo = json.loads(arquivo.read_text(encoding="utf-8"))
        return salvo["dados"], salvo["problemas"], True
    img = Image.open(io.BytesIO(imagem_bytes))
    dados, problemas = validar(extrair_json(
        perguntar_vlm(PROMPT, img, sistema=SISTEMA, json_mode=True, max_tokens=300)))
    arquivo.write_text(json.dumps({"dados": dados, "problemas": problemas}, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    return dados, problemas, False


# ---------- Memória do jogo (sobrevive aos recarregamentos do Streamlit) ----------
ss = st.session_state
ss.setdefault("placar", {"Crianças": 0, "Robô": 0})
ss.setdefault("historico", [])
ss.setdefault("resultado", None)
ss.setdefault("chave_foto", None)

# Comemoração: precisa aparecer DEPOIS do recarregamento, senão some
if ss.pop("comemorar", False):
    st.balloons()

# ---------- Barra lateral: placar, regra e histórico ----------
with st.sidebar:
    st.header("🏆 Placar")
    st.caption("🧒 ganham quando o robô entende o desenho · 🤖 ganha quando não entende")
    c1, c2 = st.columns(2)
    c1.metric("🧒 Crianças", ss.placar["Crianças"])
    c2.metric("🤖 Robô", ss.placar["Robô"])
    if st.button("🔄 Zerar jogo"):
        ss.placar, ss.historico, ss.resultado = {"Crianças": 0, "Robô": 0}, [], None
        st.rerun()

    st.header("📜 Histórico")
    for r in reversed(ss.historico):
        st.image(r["miniatura"], width=100)
        st.caption(f"{'✅ Entendeu' if r['acertou'] else '❌ Não entendeu'} — {r['palpite']}")

# ---------- Tela principal ----------
st.title("Sou um robô que tenta adivinhar o seu desenho 🤖")
st.caption("👨‍👩‍👧 Use com um adulto por perto: a foto do desenho é enviada a um serviço de IA na internet. "
           "Fotografe só o papel, sem rostos e sem nomes.")
st.write("✏️ **Desenhe com capricho:** se eu entender o seu desenho, **você ganha o ponto!**")

# st.radio executa SÓ a opção escolhida: a câmera só liga quando for selecionada
modo = st.radio("Como você quer mostrar o desenho?", ["📁 Enviar foto", "📷 Câmera"], horizontal=True)
if modo == "📁 Enviar foto":
    foto = st.file_uploader("Envie a foto do desenho", type=["jpg", "jpeg", "png"])
else:
    st.warning("Aponte a câmera **só para o desenho**, sem rostos.")
    foto = st.camera_input("Tire uma foto do desenho")

if foto:
    # Trocou de foto? Então apaga o palpite anterior
    chave = f"{foto.name}-{foto.size}"
    if chave != ss.chave_foto:
        ss.chave_foto, ss.resultado = chave, None

    try:
        img = Image.open(foto)
    except UnidentifiedImageError:
        st.error("😕 Não consegui abrir essa imagem. Envie uma foto em JPG ou PNG.")
        st.stop()
    st.image(img, width=350)

    if ss.resultado is None and st.button("🔮 Adivinhar!", type="primary"):
        try:
            with st.spinner("Hmm... deixa eu pensar..."):
                dados, problemas, do_cache = analisar(foto.getvalue())
            ss.resultado = {"dados": dados, "problemas": problemas, "cache": do_cache}
            st.rerun()
        except groq.AuthenticationError:
            st.error("🔑 Chave da API inválida. Confira a GROQ_API_KEY no arquivo .env.")
        except groq.APIConnectionError:
            st.error("📡 Sem conexão com a internet ou com o serviço de IA. Tente de novo.")
        except RuntimeError as e:  # limite de uso do Groq (o vlm_client explica quanto esperar)
            st.error(f"⏳ O robô está cansado (limite de uso gratuito). {str(e).split(' Detalhe:')[0]}")
        except ValueError:         # inclui JSON quebrado
            st.error("🤪 O robô se confundiu. Clique em Adivinhar de novo.")
        except Exception as e:
            st.error(f"😵 Erro inesperado: {e}")

# ---------- Palpite atual + botões do jogo ----------
if foto and isinstance(ss.resultado, dict):
    dados, problemas = ss.resultado["dados"], ss.resultado["problemas"]
    st.subheader(dados.get("palpite") or "Hmm, não consegui adivinhar...")
    if dados.get("confianca") == "baixa":
        st.info("🤔 Esse foi difícil! Não tenho muita certeza.")
    if ss.resultado.get("cache"):
        st.caption("♻️ Resposta já salva deste desenho: não gastou tokens.")

    st.write("**E aí, acertei?**")
    b1, b2 = st.columns(2)
    resposta = None
    if b1.button("✅ Acertou!", use_container_width=True):
        resposta = True
    if b2.button("❌ Errou!", use_container_width=True):
        resposta = False

    if resposta is not None:
        # NOVA REGRA: robô entendeu → ponto para a criança (desenho claro); não entendeu → ponto para o robô
        ss.placar["Crianças" if resposta else "Robô"] += 1
        miniatura = img.copy()
        miniatura.thumbnail((150, 150))
        ss.historico.append({"palpite": dados.get("palpite", ""), "acertou": resposta, "miniatura": miniatura})
        ss.resultado = "respondido"
        ss.comemorar = resposta   # balões quando a criança ganha o ponto
        st.rerun()

    with st.expander("🔍 Detalhes (JSON do modelo)"):
        st.json(dados)
    if problemas:
        st.warning("Problemas na resposta do modelo: " + "; ".join(problemas))

if ss.resultado == "respondido":
    st.success("Rodada registrada no placar! Envie outro desenho para jogar de novo. 🎉")
