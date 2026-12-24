# ============================================================================
# JARVIS — HERMES SMART AI ROUTER (v1.0)
# Inspired by NousResearch/hermes-agent style task-aware model routing.
# Automatically picks the best AI provider + model for each task type.
# Drop-in upgrade for core/brain.py — zero breaking changes.
# ============================================================================
"""
HOW IT WORKS
─────────────────────────────────────────────────────────────────────────────
1. Task Classifier   → reads user query, detects task type (code, vision,
                       creative, math, chat, search, automation).
2. Provider Router   → ranks available (key-present) providers per task type.
3. Fallback Chain    → tries providers in order; if one fails, moves to next.
4. Result Tag        → response prefix shows which model answered (e.g. [Gemini 2.5 Pro]).

USAGE
─────────────────────────────────────────────────────────────────────────────
  from core.hermes_router import HermesRouter
  router = HermesRouter(brain_instance)      # pass your JarvisBrain object
  reply  = router.ask(user_query)
─────────────────────────────────────────────────────────────────────────────
"""

import re

# ── Free AI (no key needed — Cloudflare Workers AI) ───────────────────────────
try:
    from core.free_ai import FreeAI as _FreeAI
    _free_ai = _FreeAI()
    _FREE_AI_AVAILABLE = True
except Exception:
    _free_ai = None
    _FREE_AI_AVAILABLE = False

# ── Task type keywords ────────────────────────────────────────────────────────
_TASK_MAP = {
    "code": [
        "code", "script", "function", "debug", "fix bug", "refactor",
        "python", "javascript", "html", "css", "java", "c++", "sql",
        "write a program", "কোড", "প্রোগ্রাম", "স্ক্রিপ্ট",
    ],
    "math": [
        "calculate", "math", "equation", "formula", "integral", "derivative",
        "solve", "percent", "statistics", "গণিত", "হিসাব", "সমীকরণ",
    ],
    "creative": [
        "story", "poem", "write", "essay", "lyrics", "creative",
        "গল্প", "কবিতা", "লেখ", "রচনা",
    ],
    "search": [
        "search", "find", "look up", "who is", "what is", "when did",
        "latest", "news", "খোঁজ", "কে", "কী", "কখন",
    ],
    "vision": [
        "image", "photo", "picture", "see", "describe image", "read image",
        "ছবি", "দেখ", "ইমেজ",
    ],
    "automation": [
        "open", "close", "click", "mouse", "keyboard", "screenshot",
        "run", "execute", "খোলো", "বন্ধ", "ক্লিক", "কমান্ড",
    ],
    "chat": [],  # default / fallback
}

# ── Provider priority per task ────────────────────────────────────────────────
# Higher index = tried later (lower priority)
_TASK_PRIORITY = {
    "code":       ["Anthropic", "OpenAI", "Gemini", "Groq", "DeepSeek", "Mistral"],
    "math":       ["Gemini", "OpenAI", "Anthropic", "DeepSeek", "Groq"],
    "creative":   ["Anthropic", "Gemini", "OpenAI", "Cohere", "Mistral", "Groq"],
    "search":     ["Gemini", "Groq", "OpenAI", "Anthropic"],
    "vision":     ["Gemini", "OpenAI", "Anthropic"],
    "automation": ["Gemini", "OpenAI", "Groq"],
    "chat":       ["Gemini", "Groq", "OpenAI", "Anthropic", "Cohere", "Mistral", "DeepSeek"],
}

# ── Free/cheap providers (tried first when user has no paid key) ──────────────
_FREE_PRIORITY = ["Gemini", "Groq", "DeepSeek"]


class HermesRouter:
    """Smart AI router — task-aware provider selection with fallback chain."""

    def __init__(self, brain):
        """
        Parameters
        ──────────
        brain : JarvisBrain instance from core/brain.py
            Must expose: brain.ask_gemini(), brain.ask_openai_compat(),
            brain.ask_anthropic(), brain.ask_groq(), brain.ask_cohere(),
            brain.ask_mistral(), brain.ask_deepseek()
            and brain.available_providers() → list[str]
        """
        self.brain = brain
        self._last_task = "chat"
        self._last_provider = "Unknown"

    # ── Public API ─────────────────────────────────────────────────────────────

    def ask(self, query: str) -> str:
        """Route query to best available provider. FREE AI first, then paid."""
        task = self._classify(query)
        self._last_task = task

        # 1. Try Free AI first (Cloudflare Workers AI — no key needed)
        if _FREE_AI_AVAILABLE and _free_ai:
            try:
                from core.free_ai import CODE_MODEL, CREATIVE_MODEL
                model = CODE_MODEL if task == "code" else \
                        CREATIVE_MODEL if task == "creative" else None
                result = _free_ai.chat(query, model=model) if model else _free_ai.chat(query)
                if result and not result.startswith("JARVIS [Offline]") and not result.startswith("JARVIS [Free AI Error]"):
                    self._last_provider = "Cloudflare Free AI"
                    return result
            except Exception as e:
                print(f"[HermesRouter] Free AI failed: {e}")

        # 2. Fall back to paid providers in priority order
        order = self._build_order(task)
        for provider in order:
            try:
                result = self._call(provider, query)
                if result:
                    self._last_provider = provider
                    return f"[{provider}] {result}"
            except Exception as e:
                print(f"[HermesRouter] {provider} failed: {e}")
                continue

        # 3. Offline brain
        self._last_provider = "Offline"
        return self.brain.rule_based_ai(query) if hasattr(self.brain, "rule_based_ai") else \
               "JARVIS offline — no connection available."

    def status(self) -> dict:
        """Return last routing decision for display in panel."""
        free_status = _free_ai.status() if _FREE_AI_AVAILABLE and _free_ai else {"online": False}
        return {
            "task":      self._last_task,
            "provider":  self._last_provider,
            "available": self._available(),
            "free_ai":   free_status,
        }

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _classify(self, query: str) -> str:
        q = query.lower()
        for task, keywords in _TASK_MAP.items():
            if any(kw in q for kw in keywords):
                return task
        return "chat"

    def _available(self) -> list:
        """Ask brain which providers have a valid key loaded."""
        if hasattr(self.brain, "available_providers"):
            return self.brain.available_providers()
        # Fallback: check by trying known provider list
        return getattr(self.brain, "_available_providers", [])

    def _build_order(self, task: str) -> list:
        priority = _TASK_PRIORITY.get(task, _TASK_PRIORITY["chat"])
        available = self._available()
        # Filter to those with keys; keep priority order
        ordered = [p for p in priority if p in available]
        # Append any available providers not in priority list
        for p in available:
            if p not in ordered:
                ordered.append(p)
        return ordered

    def _call(self, provider: str, query: str):
        """Dispatch to the correct brain method."""
        b = self.brain
        dispatch = {
            "Gemini":    getattr(b, "ask_gemini",         None),
            "OpenAI":    getattr(b, "ask_openai_compat",  None),
            "Anthropic": getattr(b, "ask_anthropic",      None),
            "Groq":      getattr(b, "ask_groq",           None),
            "Cohere":    getattr(b, "ask_cohere",         None),
            "Mistral":   getattr(b, "ask_mistral",        None),
            "DeepSeek":  getattr(b, "ask_deepseek",       None),
        }
        fn = dispatch.get(provider)
        if fn is None:
            # Try generic think() with provider hint
            if hasattr(b, "think"):
                return b.think(query)
            return None
        return fn(query)
