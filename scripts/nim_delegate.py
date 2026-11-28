"""Hand a small job to a free NVIDIA-hosted model (build.nvidia.com).

Think of it like this: Claude is the manager. For easy, checkable jobs the
manager can pass a note to a helper. This file is the "note passer".

Rules of the road (also in CLAUDE.md):
  * Only send PUBLIC or non-sensitive text. Prompts leave this machine.
  * Never use the answer as a pass/fail judge. Gates (G2, verify_briefs.py)
    stay plain code. Check the helper's answer with a script afterwards.

Usage:
    python scripts/nim_delegate.py light  prompt.txt
    python scripts/nim_delegate.py medium prompt.txt
    python scripts/nim_delegate.py heavy  prompt.txt
Needs env var NVIDIA_API_KEY. Uses only the Python standard library.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

# Each tier lists models in order of preference. If the first one fails,
# we try the next. Tiers mirror how we use Claude models:
#   light  ~ Haiku  : tagging, reformatting, tiny summaries
#   medium ~ Sonnet : normal drafting, mechanical orchestration steps
#   heavy  ~ Opus   : harder reasoning (still check the answer!)
TIERS = {
    "light": ["nvidia/nemotron-3.5-bolt-e4b", "nvidia/nemotron-3.5-lightning-30b-a3b"],
    "medium": ["nvidia/nemotron-3.5-lightning-30b-a3b", "minimaxai/minimax-m3.1-flash"],
    "heavy": ["nvidia/nemotron-3-ultra-550b-a55b", "moonshotai/kimi-k3.1-pro"],
}

RETRIES_PER_MODEL = 2
WAIT_SECONDS = 3  # polite pause before retrying (free tier is rate-limited)


# Big on purpose: "thinking" models spend tokens reasoning BEFORE they answer.
# With 1024, nemotron-3.5-lightning used every token thinking and replied "".
def build_request(model, prompt, api_key, max_tokens=8192):
    """Make the HTTP request object (no network happens here)."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
    }
    return urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
    )


def send(request, timeout=120):
    """Send the request and return the parsed JSON reply."""
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.load(reply)


def pull_text(reply):
    """Get the answer text out of the reply. Raise if there is none."""
    choice = reply["choices"][0]
    text = choice["message"].get("content")
    if not text:
        # finish_reason "length" = ran out of tokens (often while thinking)
        raise ValueError("empty content, finish_reason=%s" % choice.get("finish_reason"))
    return text.strip()


def ask_one_model(model, prompt, api_key, sender=send):
    """Ask ONE model, retrying a couple of times. Raise if it keeps failing."""
    last_error = None
    for attempt in range(RETRIES_PER_MODEL):
        try:
            reply = sender(build_request(model, prompt, api_key))
            return pull_text(reply)
        # OSError covers URLError, HTTPError and timeouts on every Python 3.x
        except (OSError, ValueError, KeyError) as err:
            last_error = err
            if attempt + 1 < RETRIES_PER_MODEL:
                time.sleep(WAIT_SECONDS)
    raise RuntimeError("%s failed: %s" % (model, last_error))


def delegate(tier, prompt, api_key=None, sender=send):
    """Run a prompt on a tier. Returns (model_used, answer_text)."""
    if tier not in TIERS:
        raise ValueError("tier must be one of %s" % list(TIERS))
    api_key = api_key or os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        raise RuntimeError("NVIDIA_API_KEY is not set")
    problems = []
    for model in TIERS[tier]:
        try:
            return model, ask_one_model(model, prompt, api_key, sender)
        except RuntimeError as err:
            problems.append(str(err))
    raise RuntimeError("all models failed: " + " | ".join(problems))


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    tier, prompt_path = argv[1], argv[2]
    with open(prompt_path, encoding="utf-8") as f:
        prompt = f.read()
    model, answer = delegate(tier, prompt)
    print("# model: " + model, file=sys.stderr)  # log line, not part of answer
    print(answer)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
