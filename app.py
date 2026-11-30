# app.py — jogo "A IA adivinha seu desenho!" (interface Streamlit)
# Uso: uv run streamlit run app.py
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

# ---------- Memória do jogo (sobrevive aos recarregamentos do Streamlit) ----------
ss = st.session_state
ss.setdefault("placar", {"Robô": 0, "Crianças": 0})
ss.setdefault("historico", [])      # lista de rodadas já respondidas
ss.setdefault("resultado", None)    # palpite atual, ainda sem resposta da criança
ss.setdefault("chave_foto", None)   # identifica a foto atual, para limpar o palpite ao trocar de foto

# ---------- Barra lateral: placar e histórico ----------
with st.sidebar:
    st.header("🏆 Placar")
    c1, c2 = st.columns(2)
    c1.metric("🤖 Robô", ss.placar["Robô"])
    c2.metric("🧒 Crianças", ss.placar["Crianças"])
    if st.button("🔄 Zerar jogo"):
        ss.placar, ss.historico, ss.resultado = {"Robô": 0, "Crianças": 0}, [], None
        st.rerun()

    st.header("📜 Histórico")
    for r in reversed(ss.historico):
        st.image(r["miniatura"], width=100)
        st.caption(f"{'✅ Acertou' if r['acertou'] else '❌ Errou'} — {r['palpite']}")

# ---------- Tela principal ----------
st.title("Sou um robô que tenta adivinhar o seu desenho 🤖")
st.caption("👨‍👩‍👧 Use com um adulto por perto: a foto do desenho é enviada a um serviço de IA na internet. "
           "Fotografe só o papel, sem rostos e sem nomes.")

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
                dados, problemas = validar(extrair_json(
                    perguntar_vlm(PROMPT, img, sistema=SISTEMA, json_mode=True, max_tokens=300)))
            ss.resultado = {"dados": dados, "problemas": problemas}
            st.rerun()
        except groq.AuthenticationError:
            st.error("🔑 Chave da API inválida. Confira a GROQ_API_KEY no arquivo .env.")
        except groq.APIConnectionError:
            st.error("📡 Sem conexão com a internet ou com o serviço de IA. Tente de novo.")
        except RuntimeError as e:  # limite de uso do Groq (o vlm_client explica quanto esperar)
            st.error(f"⏳ O robô está cansado (limite de uso gratuito). {str(e).split(' Detalhe:')[0]}")
        except ValueError:    # inclui JSON quebrado (json.JSONDecodeError)
            st.error("🤪 O robô se confundiu. Clique em Adivinhar de novo.")
        except Exception as e:
            st.error(f"😵 Erro inesperado: {e}")

# ---------- Palpite atual + botões do jogo ----------
if foto and isinstance(ss.resultado, dict):
    dados, problemas = ss.resultado["dados"], ss.resultado["problemas"]
    st.subheader(dados.get("palpite") or "Hmm, não consegui adivinhar...")
    if dados.get("confianca") == "baixa":
        st.info("🤔 Esse foi difícil! Não tenho muita certeza.")

    st.write("**E aí, acertei?**")
    b1, b2 = st.columns(2)
    resposta = None
    if b1.button("✅ Acertou!", use_container_width=True):
        resposta = True
    if b2.button("❌ Errou!", use_container_width=True):
        resposta = False

    if resposta is not None:
        ss.placar["Robô" if resposta else "Crianças"] += 1
        miniatura = img.copy()
        miniatura.thumbnail((150, 150))
        ss.historico.append({"palpite": dados.get("palpite", ""), "acertou": resposta, "miniatura": miniatura})
        ss.resultado = "respondido"   # marca a rodada como encerrada
        st.balloons() if not resposta else st.snow()
        st.rerun()

    with st.expander("🔍 Detalhes (JSON do modelo)"):
        st.json(dados)
    if problemas:
        st.warning("Problemas na resposta do modelo: " + "; ".join(problemas))

if ss.resultado == "respondido":
    st.success("Rodada registrada no placar! Envie outro desenho para jogar de novo. 🎉")
