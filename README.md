# memmry (python sdk)

Memory for your AI agents, in three calls: create a vault, push what happened, pull back what matters.

This is the Python client for the memmry API at `https://api.memmry.ai`. It's small on purpose: ~1,500 lines, three dependencies (httpx, pydantic, python-dotenv), a sync client and an async one.

```python
import time
from memmry import Memmry

with Memmry() as client:                      # reads MEMMRY_API_KEY
    vault = client.vaults.create("sara")
    client.vaults.push(vault.vault_id, "user: my order is late\nagent: refunded it")
    time.sleep(20)                            # indexing runs in the background
    hits = client.vaults.pull(vault.vault_id, "what happened with the late order")
```

## Install

Not on PyPI yet, so install straight from GitHub:

```bash
pip install "memmry @ git+https://github.com/memmry-ai/sdk_python_memmry.git"            # the client
pip install "memmry[agent] @ git+https://github.com/memmry-ai/sdk_python_memmry.git"     # + MemmryAgent and the LiteLLM tools
pip install "memmry[claude] @ git+https://github.com/memmry-ai/sdk_python_memmry.git"    # + the Anthropic tools
pip install "memmry[all] @ git+https://github.com/memmry-ai/sdk_python_memmry.git"       # everything
```

Working on the SDK itself? Clone it and use `pip install -e '.[all]'`.

Python 3.11 or newer.

## Get a key

Make an agent key at app.memmry.ai under **Keys**. The raw key is shown once, so copy it then. Keep it on your server; whoever holds it can do whatever its grants allow.

```bash
export MEMMRY_API_KEY=xysq_ak_...
```

(Yes, keys still start with `xysq_ak_`. memmry runs on the same engine as xysq, and the key format didn't change.) To keep it in a `.env` file instead, call `load_dotenv()` from python-dotenv (already a dependency) before you make the client, as the examples do.

## How it fits together

You can think of memmry as a filing cabinet that reads what you file.

- **Project = a tenant.** A named set of vaults. One project per customer of yours is the usual shape.
- **Vault = one memory.** Every push and pull names one vault. One vault per end user, per workspace or per agent are all common.
- **Push = save it verbatim.** You send what happened, turn by turn. Don't summarize; the server pulls the details out in the background, so a fresh push is pull-able shortly after (the examples wait 20 seconds to be safe).
- **Pull = ask a question.** You get back ranked items, the most relevant first.
- **Thread = a live conversation.** Ordered turns you append and read back mid-conversation. The server folds them into the vault's long-term memory on its own.
- **Key = a set of grants.** Each grant names a project (or one vault) and a level:

| Level | What the key can do |
|---|---|
| `read` | Pull, read threads, list metadata keys. |
| `write` | Push, replace a source, append and flush threads, tag a source, declare metadata keys. |
| `read_write` | Everything in `read` and `write`, plus delete a source and clear a thread. |
| `admin` | Everything above, plus create vaults in the project, rename them, delete vaults this key created, and manage project tags. |

A key only reaches the vaults its grants cover. Anything else answers `404`, exactly like a vault that doesn't exist.

## Vaults

All on `client.vaults`.

| Call | What it does |
|---|---|
| `create(name, project_id=None, pii_scrub=False)` | Make a vault. Needs `admin`. Pass `project_id` when the key has grants on more than one project. `pii_scrub=True` strips emails, phone numbers and any `known_pii` from every push before it's stored. |
| `list()` | The vaults this key can see. |
| `rename(vault_id, name)` | Rename a vault. |
| `delete(vault_id)` | Delete a vault and everything in it. Only a vault this same key created. Can't be undone. |
| `push(vault_id, content, title=None, metadata=None, pii=None, known_pii=None)` | Save text. Returns `PushResult(status, id)`; `id` is the new source's id. Reuse one `metadata={"session_id": ...}` across pushes from one conversation so they land in one source. |
| `pull(vault_id, query=None, limit=10, filters=None, include_meta=None)` | Ranked `VaultItem`s. Always pass a `query`: recall is semantic, so an empty one returns nothing. `limit` is capped at 50. `filters={"tags": [...]}` or `{"meta": {key: value}}` narrows it. |
| `replace_source(vault_id, source_id, content, ...)` | Rewrite a source under the same id. Use it for things that change (a policy page, a profile) so your handle stays stable. The vault catches up on its next background pass. |
| `delete_source(vault_id, source_id)` | Delete one source and the facts that came from it. Can't be undone. |
| `declare_meta_key(vault_id, key)` / `list_meta_keys(vault_id)` / `remove_meta_key(vault_id, key)` | Make a metadata key filterable. |
| `update_source_meta(vault_id, source_id, set=None, remove=None)` | Set or remove declared metadata on a source that already exists. |

```python
client.vaults.declare_meta_key(vault.vault_id, "customer")
client.vaults.push(vault.vault_id, "user: ...\nagent: ...", metadata={"customer": "acme"})
hits = client.vaults.pull(vault.vault_id, "open issues", filters={"meta": {"customer": "acme"}})
```

## Threads

The working memory of one live conversation, kept on the server, so a restarted process picks up where the last one left off. All on `client.threads`. `thread_id` is yours: any stable id up to 200 characters of `[A-Za-z0-9._:-]`, usually your own conversation id.

| Call | What it does |
|---|---|
| `append(vault_id, thread_id, role, content, turn_key=None)` | Add one turn; returns the `Turn` with its `seq`. Safe to retry: pass the same `turn_key` and you get the same turn back, not a duplicate. |
| `read(vault_id, thread_id, last_n=None, token_budget=None)` | The newest turns, oldest first. Always bounded (default 50, max 500). Check `window.truncated`. |
| `list(vault_id)` | The vault's threads, newest first. |
| `flush(vault_id, thread_id)` | Fold unflushed turns into long-term memory now. The server also does this on its own. |
| `clear(vault_id, thread_id)` | Flush, then wipe the live turns. Nothing is lost: what was flushed stays pull-able. |

```python
client.threads.append(vault.vault_id, "chat-1", "user", "hi, I'm Sara")
window = client.threads.read(vault.vault_id, "chat-1", last_n=12)
for t in window.turns:
    print(t.seq, t.role, t.content)
```

## Tags

One tag vocabulary per project. All on `client.tags`.

| Call | What it does |
|---|---|
| `list(project_id)` | The project's tags with live counts. Archived ones list last. |
| `create(project_id, name)` / `rename(project_id, tag_id, name)` | Manage the vocabulary. Needs `admin`. |
| `delete(project_id, tag_id)` / `restore(project_id, tag_id)` | Archive a tag, or bring it back. Sources keep their tags while it's archived. |
| `apply(vault_id, source_id, add=None, remove=None)` | Tag a source by name. Unknown names come back in `unknown`; nothing is made up on the fly. |

## Async

Same surface, awaitable.

```python
from memmry import AsyncMemmry

async with AsyncMemmry() as client:
    vault = await client.vaults.create("sara")
    await client.vaults.push(vault.vault_id, "user: ...\nagent: ...")
    hits = await client.vaults.pull(vault.vault_id, "what did we decide")
```

## MemmryAgent

If you don't want to run a tool loop yourself, `MemmryAgent` wraps any LiteLLM model. On every `chat()` it appends your message to a server-side thread, pulls long-term context from the vault, calls the model, and appends the reply. Needs the `agent` extra (see Install).

```python
from memmry import Memmry, MemmryAgent

client = Memmry()
vault = client.vaults.create("Support Bot")
agent = MemmryAgent(
    client=client,
    vault_id=vault.vault_id,
    model="claude-sonnet-5-5",
    api_key="sk-ant-...",
    system_prompt="You are a helpful support agent.",
    thread_id="ticket-4471",      # reuse it to resume the same conversation
)
print(agent.chat("what's our refund policy?"))
```

A fresh `MemmryAgent` on the same `(vault_id, thread_id)` resumes the same conversation, because the history lives on the server, not in your process.

## Tool calling

Or keep your own loop and give the model two tools, `memmry_pull_context` and `memmry_push_context`, bound to one vault. The model decides when to remember and when to recall.

```python
import litellm
from memmry import Memmry
from memmry.integrations.litellm import MemmryLiteLLMTools

client = Memmry()
vault = client.vaults.create("Support Bot")
tools = MemmryLiteLLMTools(client, vault.vault_id)

messages = [{"role": "user", "content": "I take my coffee black. Remember that."}]
while True:
    msg = litellm.completion(model="gpt-4o-mini", messages=messages,
                             tools=tools.definitions).choices[0].message
    messages.append(msg.model_dump(exclude_none=True))
    if not msg.tool_calls:
        break
    messages.extend(tools.execute(msg.tool_calls))   # runs the memmry calls
print(msg.content)
```

For the Anthropic SDK, `memmry.integrations.anthropic.MemmryAnthropicTools` does the same in `tool_use` format.

[examples/](examples/) has four runnable scripts: the basics, a LiteLLM loop, an Anthropic loop, and `MemmryAgent`.

## Configuration

| Setting | Default | |
|---|---|---|
| `MEMMRY_API_KEY` | none | Or pass `api_key=` to the client. |
| `MEMMRY_BASE_URL` | `https://api.memmry.ai` | Point it somewhere else, e.g. a staging host. |
| `timeout=` | `60.0` | Seconds per request. |
| `max_retries=` | `3` | Retries on 429, 500, 502, 503 and 504, with backoff. A 429's `Retry-After` is respected. |
| `agent_name=` | none | Sent as `X-Agent-Name`, so you can tell your agents apart. |

## Errors

Every error is a `MemmryError` with a `status_code`. Import them from `memmry` (its `TimeoutError` is its own, not Python's built-in).

| Exception | When |
|---|---|
| `AuthError` | 401 or 403: a bad key, a level too low for the call, or the account's free usage is used up. |
| `NotFoundError` | 404: not there, or your key has no grant on it (the two look the same on purpose). |
| `QuotaError` | 429 that outlived the retries: 240 requests a minute per key. |
| `TimeoutError` | No answer after every retry. |
| `RetryError` | A 5xx that outlived the retries. |
| `MemmryError` | Anything else (400, 409, 413, 422). Check `status_code`. |

## Limits today

- **240 requests a minute per key.**
- **25 MB per pushed item.**
- **20 live keys per account.** Revoke one to make another.
- **Free usage is capped.** Every account starts with $5 of free usage. Past it, push, source replace, thread append and thread flush answer `403`; write to hey@memmry.ai for more.
- **Indexing isn't instant.** A push is saved right away and pull-able a few seconds later.

## Where this came from

memmry runs on the same engine as xysq, so this SDK is a renamed copy of the xysq Python SDK 3.8.0 (commit `e38a97a`): same `/sdk` routes, same behavior, memmry names. The xysq SDK stays as it is.

## License

MIT.
