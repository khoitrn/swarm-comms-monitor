"""Token accounting. Adaption returns no cost field; we estimate credits from the docs price table."""

# credits per 1M tokens: (input, cached_input, output). Source: docs.adaptionlabs.ai models page, 2026-11-07.
PRICES = {
    "glm-53-flash": (0.15, 0.03, 0.50),
    "qwen3.5-397b": (0.55, 0.225, 3.50),
    "qwen3.8-27b": (0.039, 0.0039, 1.25),
    "glm-5.2": (1.40, 0.26, 4.40),
}


def _get(obj, key, default=0):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default) or default
    return getattr(obj, key, default) or default


def usage_dict(u) -> dict:
    return {
        "input": _get(u, "input_tokens"),
        "output": _get(u, "output_tokens"),
        "reasoning": _get(_get(u, "output_tokens_details", None), "reasoning_tokens"),
        "cached": _get(_get(u, "input_tokens_details", None), "cached_tokens"),
    }


def credits(model: str, usage: dict) -> float:
    pin, pcache, pout = PRICES[model]
    fresh = usage["input"] - usage["cached"]
    return (fresh * pin + usage["cached"] * pcache + usage["output"] * pout) / 1e6
