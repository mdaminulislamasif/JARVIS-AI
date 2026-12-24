"""
============================================================================
JARVIS — FREE AI ENGINE (v1.0)
Cloudflare Workers AI — 100% FREE, No API Key, Lifetime Unlimited
============================================================================

এটি OmniWork Arena-এর Cloudflare Worker-এর মাধ্যমে AI কল করে।
Worker-এ Cloudflare Workers AI binding (env.AI) ফ্রিতে দেওয়া আছে।

Available free models:
  @cf/meta/llama-3.1-8b-instruct       — General chat, Bangla support
  @cf/google/gemma-7b-it               — Google Gemma 7B
  @cf/mistral/mistral-7b-instruct-v0.1 — Mistral 7B
  @cf/qwen/qwen1.5-7b-chat             — Qwen 7B (good for code)

USAGE:
  from core.free_ai import FreeAI
  ai = FreeAI()
  reply = ai.chat("তুমি কেমন আছ?")
  print(reply)
============================================================================
"""
import urllib.request
import json
import os

API_BASE = "https://omniwork-arena-api.omniwork-arena-api.workers.dev"
FREE_CHAT_URL = f"{API_BASE}/api/v1/ai/free-chat"

DEFAULT_MODEL  = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
FAST_MODEL     = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
CODE_MODEL     = "@cf/qwen/qwen2.5-coder-7b-instruct"
CREATIVE_MODEL = "@cf/mistral/mistral-7b-instruct-v0.2"

JARVIS_SYSTEM = (
    "You are JARVIS, an Iron Man style AI assistant created by Asif. "
    "You are helpful, smart, and slightly witty. "
    "Reply in the same language the user uses: Bangla, Banglish, or English. "
    "For automation commands, start your reply with 'EXECUTE: ' followed by the command."
)


class FreeAI:
    """
    Zero-cost AI engine using Cloudflare Workers AI.
    No API key needed — works as long as you have internet.
    """

    def __init__(self, model: str = DEFAULT_MODEL, system: str = JARVIS_SYSTEM):
        self.model  = model
        self.system = system
        self._online = True

    def chat(self, query: str, model: str = None) -> str:
        """Send a message, get a reply. Free forever."""
        if not query or not query.strip():
            return "JARVIS: কিছু বলুন স্যার।"

        payload = json.dumps({
            "query":  query.strip(),
            "system": self.system,
            "model":  model or self.model,
        }).encode("utf-8")

        try:
            req = urllib.request.Request(
                FREE_CHAT_URL,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read().decode("utf-8"))
                if data.get("ok"):
                    self._online = True
                    return data.get("answer", "JARVIS: (no response)")
                else:
                    return f"JARVIS [Free AI Error]: {data.get('error', 'unknown')}"
        except Exception as e:
            self._online = False
            return f"JARVIS [Offline]: Free AI server unreachable. ({e})"

    def code(self, query: str) -> str:
        """Use code-optimized model."""
        return self.chat(query, model=CODE_MODEL)

    def creative(self, query: str) -> str:
        """Use creative writing model."""
        return self.chat(query, model=CREATIVE_MODEL)

    def is_online(self) -> bool:
        return self._online

    def status(self) -> dict:
        return {
            "provider": "Cloudflare Workers AI",
            "cost":     "FREE (no API key)",
            "model":    self.model,
            "online":   self._online,
            "endpoint": FREE_CHAT_URL,
        }


# ── Auto-select best free model by task type ─────────────────────────────────
def free_ask(query: str) -> str:
    """One-line free AI call — auto picks model by task."""
    q = query.lower()
    if any(w in q for w in ["code","script","python","javascript","function","debug"]):
        model = CODE_MODEL
    elif any(w in q for w in ["story","poem","write","creative","গল্প","কবিতা"]):
        model = CREATIVE_MODEL
    else:
        model = DEFAULT_MODEL
    return FreeAI(model=model).chat(query)


if __name__ == "__main__":
    # Quick test
    print("Testing Free AI...")
    ai = FreeAI()
    reply = ai.chat("Hello! What can you do?")
    print(f"Reply: {reply}")
    print(f"Status: {ai.status()}")
