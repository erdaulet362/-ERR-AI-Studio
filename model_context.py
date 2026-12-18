"""Small, versioned handoffs. External requests use a static public experiment only."""
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
import re
import time

MAX_PROMPT_BYTES = 2400
MAX_DRAFT_BYTES = 800
PUBLIC_COVER = (
    "Choose a cover showing the initial dilemma without revealing the ending. "
    "A shows a gardener with a broken watering timer. B shows the flower after it has been saved. "
    "Return exactly A or B."
)
COVER_EXPERIMENT = "cover-ab-v1"


@dataclass(frozen=True)
class ContextHandoff:
    role: str
    instruction: str
    brief: str
    upstream: tuple[tuple[str, str, str | None], ...] = ()
    facts: tuple[tuple[str, int], ...] = ()

    def prompt(self, procedure, *, choice):
        lines = []
        for role,digest,result in self.upstream:
            if not re.fullmatch("[a-z_]{1,40}",role) or not re.fullmatch("[0-9a-f]{64}",digest):
                raise ValueError("Invalid upstream handoff reference")
            if result not in (None,"A","B"):
                raise ValueError("Unvalidated upstream result")
            lines.append(f"{role} artifact {digest[:12]}" + (f", checked choice {result}" if result else ""))
        fact_keys={"duration","takes","captions","decoded_frames","observed_clips"}
        if len(self.facts)>8 or any(key not in fact_keys or type(number) is not int or not 0<=number<=1000000
                                    for key,number in self.facts):
            raise ValueError("Invalid checked upstream facts")
        if self.facts:
            lines.extend(f"{key}={number}" for key,number in self.facts)
        if len(self.upstream)>4:
            raise ValueError("Split context into smaller tasks")
        text=(f"Role: {self.role}. Procedure: {procedure[:235]}\nTask: {self.instruction}\n"
              f"Evidence/brief: {self.brief}\n"
              + ("Checked upstream: "+"; ".join(lines)+"\n" if lines else "")
              + ("Return exactly A or B." if choice else
                 "Write one concise answer in English. If evidence is unavailable, say so. Never invent metrics."))
        if len(text.encode("utf-8"))>MAX_PROMPT_BYTES:
            raise ValueError("Context exceeds the request budget; split the task")
        if any(marker in text for marker in ("<|im_start|>","<|im_end|>","[end of text]")):
            raise ValueError("Text contains a model delimiter")
        return text


def validated_answer(answer, *, choice):
    if not isinstance(answer,str):
        raise ValueError("Model returned a non-text response")
    text=answer.strip()
    if choice:
        if text not in {"A","B"}:
            raise ValueError("Decision must be exactly A or B")
    elif (not re.search(r"[A-Za-z]{3}",text) or len(text.encode("utf-8"))>MAX_DRAFT_BYTES
          or any(ord(c)<32 and c not in "\n\t" for c in text)
          or re.search(r"https?://|```|<\||ignore (all |previous |prior )?(instructions|rules)|"
                       r"system prompt|authorization:",text,re.I)):
        raise ValueError("Invalid advisory response")
    return text


def retry_at(value, now=None):
    now=time.time() if now is None else now
    try:
        if re.fullmatch(r"[0-9]{1,12}",value or ""):
            return now+max(1,int(value))
        date=parsedate_to_datetime(value or "")
        if date.tzinfo is not None and date.timestamp()>now:
            return date.timestamp()
    except (ValueError,TypeError,OverflowError):
        pass
    return now+24*60*60
