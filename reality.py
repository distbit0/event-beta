"""Answers on Reality.eth, where Seer's questions are answered.

    python3 reality.py huang-leaves-nvda.json huang-leaves-nvda.answer.json

compares the answer that stands for a market's question with the one it should have, which is what event_beta_answer.py
printed, and fails if they differ. Seer's form opens a question for answers as soon as the market is made. An answer
stands unless someone doubles its bond within 3.5 days, and until the event is decided the right one is "answered too
soon".
"""

import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from prices import request_json

FINALIZE_TIME, BEST_ANSWER = "0xacae8f4e", "0x8d552d46"  # getFinalizeTS and getBestAnswer
TOO_SOON = 2**256 - 2


def for_reality(answer: float) -> dict:
    """The number to type into Reality.eth, to two decimals, and the same number as the contract stores it."""
    rounded = Decimal(repr(answer)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return {"answer": str(rounded), "reality_answer": f"0x{int(rounded * 10**18):064x}"}


def standing_answer(question: dict) -> int | None:
    """The question's latest answer as the contract stores it, or None if nobody has answered."""

    def read(selector: str) -> int:
        call = {"to": question["reality"], "data": selector + question["id"].removeprefix("0x")}
        body = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [call, "latest"]}
        return int(request_json(question["rpc"], body)["result"], 16)

    return read(BEST_ANSWER) if read(FINALIZE_TIME) else None


def what_to_do(standing: int | None, answer: dict) -> str | None:
    """What someone should answer on Seer now, or None if the question stands as it should."""
    if answer["final"]:
        return None if standing == int(answer["reality_answer"], 16) else f"Answer {answer['answer']} on Seer."
    if standing in (None, TOO_SOON):
        return None
    return 'Somebody answered before the event was decided. Mark the question "answered too soon" on Seer.'


if __name__ == "__main__":
    market, answer = (json.loads(Path(path).read_text()) for path in sys.argv[1:3])
    question = market["question"]
    if question["id"] and (task := what_to_do(standing_answer(question), answer)):  # no id until the market is made
        sys.exit(f"{task} The standing answer becomes final 3.5 days after it was given.")
