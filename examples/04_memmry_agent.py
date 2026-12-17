"""
Example 04 -- MemmryAgent (batteries included)

If you don't want to run the tool loop yourself, MemmryAgent wraps a LiteLLM model
and handles memory on every chat() call: it keeps the conversation in a
server-side thread and pulls long-term context from one vault. Memory persists
across instances -- a fresh agent on the same vault knows what the first one
heard, once the background pass has run.

Setup:
    pip install -e '.[agent]'        # from the repo root
    Create a .env with:
        MEMMRY_API_KEY=xysq_ak_...    # an agent key (Keys screen at app.memmry.ai)
        ANTHROPIC_API_KEY=sk-ant-... # (or the key for LITELLM_MODEL)
"""

import os

from dotenv import load_dotenv

from memmry import Memmry, MemmryAgent

load_dotenv()

MODEL = os.environ.get("LITELLM_MODEL", "claude-sonnet-5-5")
LLM_KEY = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY", "")


def main() -> None:
    with Memmry() as client:
        vault = client.vaults.create("Agent Demo")

        agent = MemmryAgent(
            client=client,
            vault_id=vault.vault_id,
            model=MODEL,
            api_key=LLM_KEY,
            system_prompt="You are a concise, helpful assistant.",
        )

        # turn 1 teaches; the exchange is pushed automatically
        print("User: I prefer tabs over spaces in Python.")
        print("Assistant:", agent.chat("I prefer tabs over spaces in Python."), "\n")

        # a fresh agent on the SAME vault recalls it (pull happens automatically)
        agent2 = MemmryAgent(
            client=client, vault_id=vault.vault_id, model=MODEL, api_key=LLM_KEY,
            system_prompt="You are a concise, helpful assistant.",
        )
        print("User (new session): what's my Python indentation preference?")
        print("Assistant:", agent2.chat("What's my Python indentation preference?"))

        client.vaults.delete(vault.vault_id)
    print("\nDone.")


if __name__ == "__main__":
    main()
