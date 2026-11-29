# 🤖 Robô Adivinhão — um VLM tenta adivinhar desenhos de crianças

Prática 4 — Visão Computacional (CESAR School) · Aplicação com VLM

> **Para crianças (acompanhadas de um adulto) que querem desafiar a IA, o app recebe a foto de um desenho e devolve o palpite do VLM em linguagem infantil, mais um JSON com tema, cenário, período e número de pessoas. A criança diz se o robô acertou e o app mostra o placar.**

## Problema e usuário

- **Usuário:** crianças de 3 a 10 anos, sempre com um adulto por perto (pais, professores).
- **Problema:** brincar e aprender, na prática, o que uma IA consegue (e não consegue) "ver". O jogo também testa um caso difícil para modelos de visão: **desenhos infantis**, que são muito diferentes das fotos usadas no treinamento.

## Por que um VLM (e não só YOLO ou CLIP)

| Modelo | Limitação para este problema |
| --- | --- |
| YOLO | Detecta 80 classes fixas em **fotos**; um sol feito de círculo com riscos não é uma classe |
| CLIP | Escolhe a legenda mais parecida dentro de uma lista; não gera frase, não conta pessoas, não explica |
| **VLM** | Raciocina sobre formas abstratas ("círculo amarelo com raios no canto = sol"), responde em português no formato JSON pedido e fala com a criança |

## Como funciona

1. **Entrada:** foto do desenho (upload ou câmera) — `app.py`
2. **Pré-processo:** reduz para ≤ 1024 px e converte para base64 — `vlm_client.py`
3. **Prompt:** prompt de sistema (robô gentil, não inventar, não comentar sobre a criança) + tarefa com esquema JSON fixo — `prompts.py`
4. **VLM via API:** Groq, com `json_mode` e nova tentativa em limite de taxa — `vlm_client.py`
5. **Validação:** confere campos e valores permitidos — `validar()` em `prompts.py`
6. **Interface:** palpite, botões "Acertou / Errou", placar Robô × Crianças e histórico — `app.py`

### Esquema de saída (JSON)

| Campo | Valores |
| --- | --- |
| `palpite` | frase curta para a criança |
| `tema_principal` | familia_pessoas, casa, animal, natureza_paisagem, veiculo, fantasia_personagem, comida, rabisco_abstrato, outro |
| `cenario` | interno, externo, indefinido |
| `periodo` | dia, noite, indefinido |
| `qtd_pessoas` | número inteiro |
| `elementos` | lista do que aparece |
| `confianca` | baixa, media, alta |

## Modelo e API

- **Modelo:** `qwen/qwen3.8-27b` (VLM de 27 B parâmetros, texto + imagem), via [Groq](https://console.groq.com/docs/vision), plano gratuito.
- **Custo:** cada imagem ocupa cerca de 2.048 tokens de entrada; o plano gratuito limita requisições e tokens por minuto.

## Por que Streamlit

Protótipo mais rápido: `st.file_uploader` e `st.camera_input` prontos, e `st.session_state` para placar e histórico, tudo em Python puro.

## Como rodar

Pré-requisitos: Python 3.11+ e uma chave gratuita do Groq (https://console.groq.com → API Keys).

```bash
git clone https://github.com/<seu-usuario>/VC_aplicacao_VLM.git
cd VC_aplicacao_VLM

# Opção A — pip
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt

# Opção B — uv
uv sync

# Chave da API: copie o modelo e cole sua chave no .env
copy .env.example .env          # Windows  (Linux/Mac: cp .env.example .env)

streamlit run app.py            # com uv: uv run streamlit run app.py
```

Outros scripts:

- `python avaliar.py` — roda o prompt em todos os desenhos de `exemplos/` e compara com `exemplos/gabarito.csv` → `avaliacao.csv`
- `python teste_premissa.py` — teste de alucinação com premissa falsa → `resultados_premissa.txt`

## Estrutura

| Arquivo | Função |
| --- | --- |
| `app.py` | interface do jogo (Streamlit) |
| `vlm_client.py` | chamada ao VLM do Groq |
| `prompts.py` | prompt de sistema, prompt da tarefa, esquema e validação |
| `avaliar.py` | avaliação com gabarito → `avaliacao.csv` |
| `teste_premissa.py` | teste de premissa falsa → `resultados_premissa.txt` |
| `exemplos/` | desenhos de teste + `gabarito.csv` |
| `prints/` | capturas do app funcionando |
| `apresentacao.md` | roteiro da apresentação |

## Avaliação

⏳ *Preencher após os testes com os desenhos reais: nº de desenhos, acurácia por campo e placar do jogo.*

## Erros reais e limitações

**Erro 1 — alucinação de elementos duplicados.** Numa imagem com 1 casa e 1 sol, o modelo descreveu "outro sol no canto inferior esquerdo" e "outra parte da casa no canto inferior direito". **Mitigação:** prompt de sistema ("baseie-se SOMENTE no que está visível; não invente objetos"). **Resultado:** respostas com elementos inventados caíram de 50% (9/18) para 11% (2/18). Reduziu, mas não eliminou. Hipótese: o VLM divide a imagem em recortes e soma uma miniatura global, e pode "ver" o mesmo objeto duas vezes.

**Premissa falsa direta** ("de que cor é o cachorro?" sem cachorro; "quantas janelas?" sem janelas): o modelo negou corretamente em 24/24 respostas, com e sem prompt de sistema. Evidências em `resultados_premissa.txt`.

**Erro 2** — ⏳ *preencher após os desenhos reais.*

Outras limitações: contagem instável entre execuções, custo em tokens por imagem e limite por minuto do plano gratuito.

## Privacidade e segurança

- A foto do desenho é enviada a um serviço externo (Groq): **use com um adulto por perto**.
- Fotografe **só o papel**, sem rostos e sem nomes. Os desenhos deste repositório foram usados com autorização dos responsáveis.
- O modelo descreve apenas o desenho e é instruído a nunca comentar sobre a criança.
- A chave da API fica no `.env`, que está no `.gitignore` e nunca é versionado.
