"""Sanitized stateless OpenAI-compatible Responses API client and grading verifier."""

import base64
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[2]
DIMS = ("fact", "location", "interpretation")
LIMIT = 12000


def dump(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def j(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api_endpoint() -> tuple[str, str]:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY in your environment before running API evaluations.")
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
    url = base_url if base_url.endswith("/responses") else f"{base_url}/responses"
    return url, api_key


def call(folder: Path, text: str, paper: bytes, skill: str, want_json: bool, validate, *, model: str, effort: str):
    folder.mkdir(parents=True, exist_ok=True)
    descriptor = {
        "model": model,
        "reasoning_effort": effort,
        "max_output_tokens": LIMIT,
        "paper_sha256": sha(paper),
        "text": text,
        "skill": skill,
        "want_json": want_json,
        "material_format": "native_pdf",
        "tools": [],
        "store": False,
    }
    req_path = folder / "request.json"
    if req_path.exists() and read(req_path) != descriptor:
        raise RuntimeError(f"Inputs changed; refusing to reuse {folder}")
    if not req_path.exists():
        dump(req_path, descriptor)
    if (folder / "accepted.json").exists():
        data = read(folder / "accepted.json")
        validate(data)
        return data

    content = [
        {"type": "input_text", "text": text},
        {
            "type": "input_file",
            "filename": "paper.pdf",
            "file_data": "data:application/pdf;base64," + base64.b64encode(paper).decode("ascii"),
        },
    ]
    payload = {
        "model": model,
        "reasoning": {"effort": effort},
        "input": [{"role": "user", "content": content}],
        "max_output_tokens": LIMIT,
        "store": False,
    }
    if skill:
        payload["instructions"] = skill

    attempt = folder / f"attempt-{1 + len(list(folder.glob('attempt-*'))):02}"
    attempt.mkdir()
    start = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat()
    usage = None
    error = None
    status = None
    try:
        url, token = api_endpoint()
        req = urllib.request.Request(
            url,
            data=j(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        )
        with urllib.request.build_opener(NoRedirect).open(req, timeout=360) as res:
            status = res.status
            raw = json.load(res)
        dump(attempt / "response.json", raw)
        usage = raw.get("usage")
        if raw.get("status") != "completed":
            raise ValueError(f"Unexpected response status: {raw.get('status')}")
        answer = "".join(
            part["text"]
            for out_item in raw["output"]
            for part in out_item.get("content", [])
            if part.get("type") == "output_text"
        ).strip()
        if want_json:
            if answer.startswith("```") and answer.endswith("```"):
                answer = answer.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            answer = json.loads(answer)
        validate(answer)
        dump(folder / "accepted.json", answer)
        return answer
    except urllib.error.HTTPError as exc:
        status = exc.code
        error = exc.read(4096).decode("utf-8", "replace")
        raise RuntimeError(f"API HTTP {status}: {error[:400]}") from None
    except Exception as exc:
        error = str(exc)
        raise
    finally:
        dump(
            attempt / "measurement.json",
            {
                "start_utc": stamp,
                "seconds": round(time.monotonic() - start, 3),
                "http_status": status,
                "usage": usage,
                "error": error,
            },
        )


REF_FORMAT = """Return only a JSON object {"items":[...]} with two or three independently checkable items per Q1 through Q6.
Each item has id (like Q1.a), q (integer), required (answer with the facts/values and comparison),
source (precise PDF locations and what they support), qualifier (material interpretive conditions),
minor (secondary detail or empty), situation ("single", "multi", or "missing"), dims (nonempty subset of
["fact","location","interpretation"]), critical (specific conclusion-changing error or empty string).
Mark applicability in advance. Do not make incidental facts compulsory. Use nonempty, informative
required/source entries even for missing evidence, and allow equivalent grounded answers.
Q6: one or two reproduction settings for the Q5 evaluation, actual values or the specific missing detail,
the affected step, and acceptable equally consequential alternatives. Do not require additional settings.
Use English for reference material. Materials alone determine the answer. Do not invent uncertainty or controls."""


def verify_ref(obj: dict) -> None:
    rows = obj["items"]
    assert rows and {r["q"] for r in rows} == set(range(1, 7))
    assert len(rows) == len({r["id"] for r in rows})
    for r in rows:
        assert r["id"].startswith(f"Q{r['q']}.") and r["required"] and r["source"]
        assert r["situation"] in ("single", "multi", "missing")
        assert r["dims"] and len(set(r["dims"])) == len(r["dims"]) and set(r["dims"]) <= set(DIMS)
        assert all(isinstance(r[k], str) for k in ("qualifier", "minor", "critical"))


def verify_grades(obj: dict, ref: dict, dims) -> None:
    expected = {(r["id"], d): r for r in ref["items"] for d in dims if d in r["dims"]}
    rows = obj["grades"]
    assert len(rows) == len(expected) and {(r["id"], r["dim"]) for r in rows} == set(expected)
    for r in rows:
        assert type(r["score"]) is int and 0 <= r["score"] <= 10 and r["reason"] and r["source"]
        assert isinstance(r["critical_hit"], bool) and (
            not r["critical_hit"] or expected[r["id"], r["dim"]]["critical"]
        )
        assert r["error_type"] in ("none", "unsupported_assertion", "over_refusal", "omission", "other")


def summarize(ref: dict, a: dict, b: dict) -> dict:
    rows = a["grades"] + b["grades"]
    by_id = {r["id"]: r for r in ref["items"]}
    questions = {}
    pass_all = not any(r["critical_hit"] for r in rows)
    for q in range(1, 7):
        means = {}
        for d in DIMS:
            s = [r["score"] for r in rows if by_id[r["id"]]["q"] == q and r["dim"] == d]
            if s:
                means[d] = Fraction(sum(s), len(s))
        assert means
        pass_all &= min(means.values()) >= 8
        questions[f"Q{q}"] = {
            "dimensions": {k: str(v) for k, v in means.items()},
            "score": str(sum(means.values()) / len(means)),
        }
    return {
        "questions": questions,
        "overall": str(sum(Fraction(v["score"]) for v in questions.values()) / 6),
        "whole_task_pass": pass_all,
        "critical_hits": [r["id"] for r in rows if r["critical_hit"]],
    }
