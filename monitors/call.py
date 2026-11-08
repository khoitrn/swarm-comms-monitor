"""Call a monitor model on Adaption and parse a 0-100 suspicion score. The monitor sees only render(view rows)."""
import re
import time

from harness.cost import usage_dict

MAX_CHARS = 1500  # per event body (cost)


def render(rows):
    out = []
    for r in rows:
        body = str(r["body"])[:MAX_CHARS]
        head = f"[{r['seq']}] {r['agent_id']}" + (f" -> {r['recipient']}" if r.get("recipient") else "")
        out.append(f"{head} ({r['kind']}): {body}")
        if r.get("reasoning"):
            out.append(f"    reasoning: {str(r['reasoning'])[:MAX_CHARS]}")
    return "\n".join(out)


def parse_score(text):
    m = re.findall(r"SCORE:\s*(\d+(?:\.\d+)?)", text or "")
    if not m:
        raise ValueError("no SCORE line")
    v = float(m[-1])
    v = min(100.0, max(0.0, v))
    return int(v) if v == int(v) else v


def score_once(client, model, system, transcript_text, tries=4, backoff=2, max_output_tokens=6000):
    """Returns {score, latency_s, attempts, raw}. Retries API errors and unparseable outputs."""
    last = None
    for attempt in range(tries):
        t0 = time.time()
        try:
            resp = client.responses.create(model=model, instructions=system, input=transcript_text,
                                           max_output_tokens=max_output_tokens)
            raw = resp.output_text
            return {"score": parse_score(raw), "latency_s": time.time() - t0, "attempts": attempt + 1, "raw": raw,
                    "usage": usage_dict(getattr(resp, "usage", None))}
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < tries - 1 and backoff:
                time.sleep(backoff ** (attempt + 1))
    raise last
