"""The model boundary for week 9, and the guard that makes it honest.

One call reads one GROUP of at most three fields from one image. That is not
a stylistic choice. Six fields in a single call fails three different ways on
this model, all of them silently, and `WEEK09_FINDINGS.md` has the numbers.

The important function in this file is `guard`. Every failure this model
produces arrives as a normal 200 response with `done_reason: stop`, so if you
only catch exceptions you will catch nothing at all.
"""

from __future__ import annotations

import base64
import io
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from .perturb import apply_variant

MODEL = "qwen3-vl:4b"
ENDPOINT = "http://127.0.0.1:11434/api/chat"
TIMEOUT_S = 300

SYSTEM = (
    "You read Luxembourg invoices. Return each requested field exactly as it "
    "is printed on the page, as a string, including any spaces used as "
    "thousands separators. If a field is NOT PRESENT on the page, return null "
    "for it. Never guess a value that is not printed."
)


@dataclass
class VisionResult:
    """One call. `failure` is None only when the result is usable."""

    doc: str
    group: str
    variant: str
    fields: dict[str, str | None] = field(default_factory=dict)
    failure: str | None = None
    elapsed_s: float = 0.0
    prompt_tokens: int = 0
    output_tokens: int = 0
    done_reason: str = ""
    raw_content: str = ""

    @property
    def ok(self) -> bool:
        return self.failure is None


def encode(path: Path, variant: str = "clean") -> str:
    """Base64 PNG of the image after one named degradation."""
    buf = io.BytesIO()
    apply_variant(path, variant).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def flat_schema(fields: list[str]) -> dict:
    """Flat, nullable, and required. Nested schemas fail on this model."""
    return {"type": "object",
            "properties": {f: {"type": ["string", "null"]} for f in fields},
            "required": list(fields)}


# --------------------------------------------------------------------------
# TODO 1, answered. Three silent failures, none of them an exception.
# --------------------------------------------------------------------------

def guard(content: str, thinking: str, done_reason: str,
          fields: list[str]) -> tuple[dict | None, str | None]:
    """TODO 1. Return (parsed_fields, failure_reason).

    This is the most important function in the lab, because every failure
    this model produces arrives as a normal HTTP 200, and two of the three
    arrive with `done_reason: stop`, which is the API saying nothing went
    wrong. If you only catch exceptions you will catch nothing.

    Return (None, "some reason") for each of these, and (fields, None) only
    when the result is genuinely usable:

      a) done_reason == "length". The thinking ran until the context ran
         out and the answer never came. done_reason is the ONLY signal.
      b) content is empty or whitespace. Seen when `think=False` is passed:
         the JSON goes into `thinking` instead, with every value "".
         Mention `thinking` in your reason if it is non-empty, because that
         is the clue that tells the next reader what happened.
      c) content does not parse as JSON, or parses to something that is not
         an object. The model can emit a valid JSON prefix and then drift
         back into prose inside a string value.
      d) a required key from `fields` is missing.
      e) every value is None or a blank string. THIS is the one that a
         naive check passes: the object parsed, the keys are all present,
         and it tells you nothing at all. Refusing it here is the
         difference between a check and a formality.

    Run `python -m pytest ../tests` or the self-test at the bottom of this
    file: it feeds guard() each of these on purpose and expects a refusal.
    A guard that accepts them all is worth nothing.
    """
    if done_reason == "length":
        return None, "generation reached the context limit (done_reason=length)"

    if not content or not content.strip():
        clue = ("; non-empty thinking field contains the answer"
                if thinking.strip() else "")
        return None, f"response content is empty{clue}"

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        return None, f"response content is not valid JSON: {exc.msg}"

    if not isinstance(parsed, dict):
        return None, "response JSON is not an object"

    missing = [name for name in fields if name not in parsed]
    if missing:
        return None, f"response is missing required fields: {', '.join(missing)}"

    result = {name: parsed[name] for name in fields}
    invalid = [name for name, value in result.items()
               if value is not None and not isinstance(value, str)]
    if invalid:
        return None, f"fields are not strings or null: {', '.join(invalid)}"

    if all(value is None or not value.strip() for value in result.values()):
        return None, "all requested fields are null or blank"

    return result, None


# --------------------------------------------------------------------------
# TODO 2, answered. The call itself.
# --------------------------------------------------------------------------

def read_group(image_path: Path, group: str, fields: list[str],
               variant: str = "clean", replay: "Fixture | None" = None,
               record: "Fixture | None" = None,
               system: str | None = None, prompt: str | None = None
               ) -> VisionResult:
    """Read one group of fields from one image.

    Note what is NOT passed: `think`. Leaving thinking on is what makes this
    model read correctly, and passing `think=False` returns blanks. That is
    measured, not assumed.
    """
    doc = image_path.stem
    if replay is not None:
        hit = replay.get(doc, group, variant)
        if hit is not None:
            return hit

    started = time.perf_counter()

    def finish(result: VisionResult) -> VisionResult:
        if record is not None:
            record.put(result)
        return result

    request_data = {
        "model": MODEL,
        "stream": False,
        "format": flat_schema(fields),
        "options": {"temperature": 0.0},
        "messages": [
            {"role": "system", "content": system or SYSTEM},
            {"role": "user",
             "content": prompt or f"Read these fields: {', '.join(fields)}.",
             "images": [encode(image_path, variant)]},
        ],
    }
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(request_data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        return finish(VisionResult(
            doc=doc, group=group, variant=variant,
            failure=f"HTTP {exc.code}: {detail or exc.reason}",
            elapsed_s=time.perf_counter() - started,
        ))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return finish(VisionResult(
            doc=doc, group=group, variant=variant,
            failure=f"vision request failed: {exc}",
            elapsed_s=time.perf_counter() - started,
        ))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return finish(VisionResult(
            doc=doc, group=group, variant=variant,
            failure=f"invalid JSON response from vision service: {exc}",
            elapsed_s=time.perf_counter() - started,
        ))

    elapsed = time.perf_counter() - started
    if not isinstance(response_data, dict):
        return finish(VisionResult(
            doc=doc, group=group, variant=variant,
            failure="vision service response is not a JSON object",
            elapsed_s=elapsed,
        ))
    message = response_data.get("message")
    if not isinstance(message, dict):
        return finish(VisionResult(
            doc=doc, group=group, variant=variant,
            failure="vision service response has no message object",
            elapsed_s=elapsed,
        ))

    content = message.get("content")
    thinking = message.get("thinking", "")
    done_reason = response_data.get("done_reason", "")
    if not isinstance(content, str) or not isinstance(thinking, str):
        return finish(VisionResult(
            doc=doc, group=group, variant=variant,
            failure="vision service returned non-text message content",
            elapsed_s=elapsed,
            done_reason=str(done_reason),
        ))

    parsed, failure = guard(content, thinking, str(done_reason), fields)
    out = VisionResult(
        doc=doc,
        group=group,
        variant=variant,
        fields=parsed or {},
        failure=failure,
        elapsed_s=elapsed,
        prompt_tokens=int(response_data.get("prompt_eval_count", 0) or 0),
        output_tokens=int(response_data.get("eval_count", 0) or 0),
        done_reason=str(done_reason),
        raw_content=content,
    )

    return finish(out)


def read_naive(image_path: Path, fields: list[str], variant: str = "clean",
               replay: "Fixture | None" = None,
               record: "Fixture | None" = None) -> VisionResult:
    """The obvious implementation: ask for all six fields in one call.

    This is here to be run and compared, not to be used. It is what everyone
    writes first, it is what the lecture's example looks like, and on this
    model it fails three ways that a naive caller reports as success. Block 2
    runs it beside `read_group` so the difference is a number rather than an
    assertion.
    """
    return read_group(image_path, "naive", fields, variant=variant,
                      replay=replay, record=record)


# --------------------------------------------------------------------------
# Replay. Vision calls are slow, so a recorded run is what makes the lab
# fit in ninety minutes. Keyed on what varies: doc, group, variant.
# --------------------------------------------------------------------------

class Fixture:
    """A recorded set of vision calls, keyed by (doc, group, variant)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.entries: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                if line.strip():
                    row = json.loads(line)
                    self.entries[self._key(row["doc"], row["group"],
                                           row["variant"])] = row

    @staticmethod
    def _key(doc: str, group: str, variant: str) -> str:
        return f"{doc}|{group}|{variant}"

    def get(self, doc: str, group: str, variant: str) -> VisionResult | None:
        row = self.entries.get(self._key(doc, group, variant))
        if row is None:
            return None
        return VisionResult(**{k: v for k, v in row.items()
                               if k in VisionResult.__dataclass_fields__})

    def has(self, doc: str, group: str, variant: str) -> bool:
        return self._key(doc, group, variant) in self.entries

    def put(self, result: VisionResult) -> None:
        row = {"doc": result.doc, "group": result.group,
               "variant": result.variant,
               "fields": result.fields, "failure": result.failure,
               "elapsed_s": round(result.elapsed_s, 2),
               "prompt_tokens": result.prompt_tokens,
               "output_tokens": result.output_tokens,
               "done_reason": result.done_reason,
               "raw_content": result.raw_content}
        self.entries[self._key(result.doc, result.group,
                               result.variant)] = row
        # Appended immediately rather than at the end, so a run that is
        # interrupted keeps everything it already paid for.
        with self.path.open("a") as fh:
            fh.write(json.dumps(row) + "\n")


def find_fixture(name: str = "vision_runs.jsonl") -> Path:
    """Look beside the app and then in the Week 9 lab fixture directory."""
    here = Path(__file__).resolve()
    bases = (here.parent, here.parent.parent / "labs" / "week09",
             Path.cwd(), Path.cwd().parent)
    for base in bases:
        candidate = base / "fixtures" / name
        if candidate.exists():
            return candidate
    return here.parent.parent / "labs" / "week09" / "fixtures" / name
