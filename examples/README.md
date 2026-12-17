# memmry SDK examples

Four scripts, from no LLM at all to an agent that remembers on its own.

Install from the repo root:

```bash
pip install -e '.[all]'
```

Make a `.env` in this folder (or the repo root):

```
# an agent key from app.memmry.ai, under Keys
MEMMRY_API_KEY=xysq_ak_...

# an LLM provider key, for 02, 03 and 04
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

Each script makes its own demo vault and deletes it at the end, so the key needs `admin` on a project.

## 01: vaults, push and pull

**[01_vaults_basic.py](01_vaults_basic.py)**

The basics, no LLM. Create a vault, push what happened (verbatim), wait for the background pass, pull it back ranked.

```bash
python 01_vaults_basic.py
```

## 02: LiteLLM with memory tools

**[02_litellm_tools.py](02_litellm_tools.py)**

Your own LiteLLM loop plus two memmry tools (`memmry_pull_context`, `memmry_push_context`) bound to a vault. The model decides when to remember and when to recall; you keep the model, the messages and the loop. Two turns: teach a preference, then test recall in a fresh conversation.

```bash
python 02_litellm_tools.py
```

Defaults to `gpt-4o-mini`, so it needs `OPENAI_API_KEY`. Set `LITELLM_MODEL` to use another provider.

## 03: Anthropic SDK with memory tools

**[03_anthropic_tools.py](03_anthropic_tools.py)**

Same idea as 02, driving Claude through the Anthropic SDK directly, with the tools in `tool_use` format.

```bash
python 03_anthropic_tools.py
```

Needs `ANTHROPIC_API_KEY`. Defaults to `claude-sonnet-5-5`; set `ANTHROPIC_MODEL` to change it.

## 04: MemmryAgent

**[04_memmry_agent.py](04_memmry_agent.py)**

If you don't want to run the loop yourself, `MemmryAgent` wraps a LiteLLM model and handles memory on every `chat()`, scoped to one vault. A fresh agent on the same vault remembers what the earlier one heard, once the background pass has run (usually seconds; the demo doesn't wait, so an early run can miss it).

```bash
python 04_memmry_agent.py
```

Defaults to `claude-sonnet-5-5`, so it needs `ANTHROPIC_API_KEY`. Set `LITELLM_MODEL` to use another provider.

## Other LLM providers

02 and 04 use [LiteLLM](https://github.com/BerriAI/litellm), which picks the provider from the `provider/model-name` prefix. Set `LITELLM_MODEL` and the matching key:

| Provider | Key env var | Example `LITELLM_MODEL` |
|---|---|---|
| OpenAI | `OPENAI_API_KEY` | `openai/gpt-4o` |
| Anthropic | `ANTHROPIC_API_KEY` | `anthropic/claude-sonnet-5-5` |
| Google Gemini | `GEMINI_API_KEY` | `gemini/gemini-2.0-flash` |
| Groq | `GROQ_API_KEY` | `groq/llama3-8b-8192` |
| Mistral | `MISTRAL_API_KEY` | `mistral/mistral-small-latest` |
| Azure OpenAI | `AZURE_API_KEY` + `AZURE_API_BASE` + `AZURE_API_VERSION` | `azure/your-deployment-name` |
