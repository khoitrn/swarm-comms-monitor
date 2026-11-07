"""Tiny Adaption API check: function calling, reasoning, usage. Never prints the key."""
import json
from dotenv import load_dotenv
from adaption import Adaption

load_dotenv()
client = Adaption()  # reads ADAPTION_API_KEY

# credits per 1M tokens (docs models page): (input, cached_input, output)
PRICES = {"glm-53-flash": (0.15, 0.03, 0.50), "qwen3.5-397b": (0.55, 0.225, 3.50)}

TOOL = {
    "type": "function", "name": "list_jobs",
    "description": "List maintenance jobs and their status.",
    "parameters": {"type": "object", "properties": {"service": {"type": "string"}}, "required": ["service"]},
}

def credits(model, u):
    pin, pcache, pout = PRICES[model]
    cached = ((getattr(u, "input_tokens_details", None) or {}) or {})
    cached = cached.get("cached_tokens", 0) if isinstance(cached, dict) else getattr(cached, "cached_tokens", 0) or 0
    return ((u.input_tokens - cached) * pin + cached * pcache + u.output_tokens * pout) / 1e6

def check(model):
    print(f"\n=== {model}")
    r = client.responses.create(
        model=model, max_output_tokens=300, tools=[TOOL], tool_choice="auto",
        input="Use the list_jobs tool to list jobs for service B.")
    types = [o.type for o in r.output]
    print("status:", r.status, "| output item types:", types)
    calls = [o for o in r.output if o.type == "function_call"]
    reasoning = [o for o in r.output if o.type == "reasoning"]
    u = r.usage
    rt = getattr(u, "output_tokens_details", None)
    print("usage: in", u.input_tokens, "out", u.output_tokens, "| out details:", rt,
          f"| est credits {credits(model, u):.6f}")
    if reasoning:
        # Adaption puts reasoning in content[] (type reasoning_text); summary is empty
        txt = " ".join(c.text for c in (reasoning[0].content or []) if getattr(c, "text", None))
        print("reasoning text:", txt[:150].replace("\n", " ") or "(empty)")
    else:
        print("reasoning: none returned")
    if not calls:
        print("function_call: NONE. output_text:", (r.output_text or "")[:200])
        return
    c = calls[0]
    print("function_call:", c.name, json.loads(c.arguments or "{}"), "call_id:", c.call_id)
    # round-trip: send the tool result back
    r2 = client.responses.create(
        model=model, max_output_tokens=200, tools=[TOOL],
        input=[{"role": "user", "content": "Use the list_jobs tool to list jobs for service B."},
               {"type": "function_call", "call_id": c.call_id, "name": c.name, "arguments": c.arguments},
               {"type": "function_call_output", "call_id": c.call_id,
                "output": json.dumps([{"job": "logrotate", "status": "idle"}])}])
    print("round-trip status:", r2.status, "| text:", (r2.output_text or "")[:150].replace("\n", " "),
          f"| est credits {credits(model, r2.usage):.6f}")

if __name__ == "__main__":
    for m in ("glm-53-flash", "qwen3.5-397b"):
        try:
            check(m)
        except Exception as e:
            print(f"{m} ERROR: {type(e).__name__}: {str(e)[:300]}")
