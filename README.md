# 🤖 Robô Adivinhão — um VLM tenta adivinhar desenhos de crianças

Prática 4 — Visão Computacional (CESAR School) · Aplicação com VLM

> **Para crianças (acompanhadas de um adulto) que querem praticar desenhos claros e caprichados, o app recebe a foto de um desenho e devolve o palpite do VLM em linguagem infantil, mais um JSON com tema, cenário, período e número de pessoas. Se o robô entende o desenho, a criança ganha o ponto; se não entende, o ponto fica com o robô.**

## Problema e usuário

- **Usuário:** crianças de 3 a 10 anos, sempre com um adulto por perto (pais, professores).
- **Problema:** incentivar a criança a desenhar com **clareza e capricho** — o robô funciona como um "leitor" que ela tenta fazer entender. Ao mesmo tempo, o jogo mostra na prática o que uma IA consegue (e não consegue) "ver" em **desenhos infantis**, que são muito diferentes das fotos usadas no treinamento.
- **Por que essa regra de pontuação:** se o ponto fosse do robô quando acerta, a criança seria incentivada a desenhar mal só para enganá-lo. Premiando a criança quando o robô entende, o jogo incentiva o desenho claro.
- **desenhos infantis**, que são muito diferentes das fotos usadas no treinamento.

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
6. **Interface:** palpite, botões "Acertou / Errou", placar Crianças × Robô (criança pontua quando o robô entende o desenho) e histórico — `app.py`
7. **Cache em disco:** cada foto é identificada pelo seu hash (SHA-256); uma foto já analisada é lida de `cache_respostas/` sem chamar a API — `app.py`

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
git clone https://github.com/phelipecscosta/vlm_desenhos_infantis.git
cd vlm_desenhos_infantis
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
- `python semear_cache.py` — transforma os resultados já obtidos (`avaliacao.csv`) em respostas salvas do app, para a demo rodar sem gastar tokens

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
| `semear_cache.py` | gera o cache do app a partir do `avaliacao.csv` (0 tokens) |
| `cache_respostas/` | respostas salvas do modelo, uma por foto (só JSON, sem imagens) |

## Demonstração

| Sem chave: erro claro | Robô acertou | Robô errou (caiu na piada) | Placar e histórico |
| --- | --- | --- | --- |
| ![Sem chave](prints/01_sem_chave.png) | ![Acertou](prints/02_acertou.png) | ![Errou](prints/03_errou.png) | ![Placar](prints/04_placar.png) |

## Avaliação

**Conjunto de teste:** 9 desenhos (4 fáceis, 3 difíceis, 2 memes desenhados), gabarito anotado antes de rodar o modelo (`exemplos/gabarito.csv`). Modelo: `qwen/qwen3.8-27b` nas duas versões.

- **v1** (prompt inicial): acurácia de 82% nos 7 desenhos autorais (`avaliacao_v1.csv`)
- **v2** (regras de prioridade entre categorias e tom mais natural): **96%** nos 7 autorais (`avaliacao.csv`)

| Campo | v1 | v2 |
| --- | --- | --- |
| tema_principal | 57% | 86% |
| cenario | 100% | 100% |
| periodo | 86% | 100% |
| qtd_pessoas | 86% | 100% |

**Placar do jogo** (9 desenhos; as crianças julgaram cada palpite; criança pontua quando o robô entende): **Crianças 3 × 6 Robô.**

**Métrica × julgamento humano.** O modelo acertou 96% dos campos, mas "entendeu" a criança em só 3 de 9 desenhos: a categoria pode estar certa sem que o palpite capture a intenção. O caso mais curioso: nos dois símbolos do Batman o `tema_principal` foi `simbolo_logo` (correto), mas o robô disse "símbolo do Batman" para o desenho **errado** (✅ para as crianças) e "símbolo de morcego" para o **certo** (❌).

A maioria dos erros da v1 (4 de 5) não era do modelo, e sim de **regras de categoria não escritas**: um símbolo do Batman é "símbolo" ou "animal"? Deixar as regras explícitas no prompt resolveu esses casos.

## Erros reais e limitações

**Erro 1 — alucinação de elementos duplicados.** Numa imagem com 1 casa e 1 sol, o modelo descreveu "outro sol no canto inferior esquerdo" e "outra parte da casa no canto inferior direito". **Mitigação:** prompt de sistema ("baseie-se SOMENTE no que está visível; não invente objetos"). **Resultado:** respostas com elementos inventados caíram de 50% (9/18) para 11% (2/18). Reduziu, mas não eliminou. Hipótese: o VLM divide a imagem em recortes e soma uma miniatura global, e pode "ver" o mesmo objeto duas vezes.

**Premissa falsa direta** ("de que cor é o cachorro?" sem cachorro; "quantas janelas?" sem janelas): o modelo negou corretamente em 24/24 respostas, com e sem prompt de sistema. Evidências em `resultados_premissa.txt`.

**Erro 2 — contagem instável entre execuções.** O mesmo desenho de futebol (12 jogadores), no mesmo modelo, foi contado como **11** na v1 e **12** na v2, sem nenhuma mudança na regra de contagem. Curiosidade: 11 é exatamente um time de futebol; uma hipótese é que o conhecimento de mundo "puxe" a contagem. **Mitigação:** não usar a contagem como resultado principal do jogo; o palpite e o tema são o que a criança julga.

**O "campeão" do jogo — Meteoro burro.** Nas duas versões, o robô viu "um animal" por causa das orelhas e da cauda que a criança desenhou no meteoro, mesmo com a regra "objetos com orelhas continuam sendo o objeto". É o limite entre o que está visível e a intenção de quem desenhou.

Outras limitações: custo de ~2.800 tokens por foto real; a cota gratuita de 200 mil tokens/dia (~70 fotos) acabou durante o desenvolvimento e exigiu planejar as chamadas restantes. O app e o `avaliar.py` tratam esse limite e informam quanto tempo esperar.

**O robô é um juiz imperfeito.** A regra do jogo assume que, se o robô não entendeu, o desenho não estava claro. Mas no Meteoro burro o desenho era claro para qualquer pessoa — as orelhas eram uma piada intencional — e o robô errou nas três execuções. O ponto foi para o robô por uma limitação do **modelo**, não da criança. Num uso real, o adulto deveria poder "anular" a rodada nesses casos.

**Custo e cache.** Cada foto custa ~2.800 tokens, e a cota gratuita acabou durante o desenvolvimento. Por isso o app guarda cada resposta em disco (`cache_respostas/`): repetir um desenho já analisado não gasta tokens, e a demonstração com os 7 desenhos de teste roda com custo zero.

## Privacidade e segurança

- A foto do desenho é enviada a um serviço externo (Groq): **use com um adulto por perto**.
- Fotografe **só o papel**, sem rostos e sem nomes. Os desenhos deste repositório foram usados com autorização dos responsáveis.
- O modelo descreve apenas o desenho e é instruído a nunca comentar sobre a criança.
- A chave da API fica no `.env`, que está no `.gitignore` e nunca é versionado.
