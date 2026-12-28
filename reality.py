"""Answers on Reality.eth, where Seer's questions are answered.

    python3 reality.py huang-leaves-nvda.json huang-leaves-nvda.answer.json

compares the answer that stands for a market's question with the one it should have, which is what event_beta_answer.py
printed, and fails if somebody has to act. Seer's form opens a question for answers as soon as the market is made. An
answer stands unless someone doubles its bond within 3.5 days, and until the event is decided the right one is "answered
too soon". Once that is final, anyone can reopen the question. That makes a new question, whose answer the market pays.
"""

import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import NamedTuple

from prices import request_json

# reopened_questions, getFinalizeTS, isFinalized and getBestAnswer
REOPENED_AS, FINALIZE_TIME, IS_FINAL, BEST_ANSWER = "0xc081d8a3", "0xacae8f4e", "0x7f8d429e", "0x8d552d46"
TOO_SOON = 2**256 - 2


class Standing(NamedTuple):
    answer: int | None  # as the contract stores it, or None if nobody has answered
    final: bool


def for_reality(answer: float) -> dict:
    """The number to type into Reality.eth, to two decimals, and the same number as the contract stores it."""
    rounded = Decimal(repr(answer)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return {"answer": str(rounded), "reality_answer": f"0x{int(rounded * 10**18):064x}"}


def standing_answer(question: dict) -> Standing:
    """The answer that the market pays if nobody changes it. If the question was reopened, that is the new question's. It
    can't be reopened in turn: if it is settled too soon as well, the original one gets the next replacement."""

    def read(selector: str, question_id: str) -> int:
        call = {"to": question["reality"], "data": selector + question_id.removeprefix("0x")}
        body = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [call, "latest"]}
        return int(request_json(question["rpc"], body)["result"], 16)

    replacement = read(REOPENED_AS, question["id"])
    current = f"0x{replacement:064x}" if replacement else question["id"]
    answered = read(FINALIZE_TIME, current)
    return Standing(read(BEST_ANSWER, current) if answered else None, bool(read(IS_FINAL, current)))


def what_to_do(standing: Standing, answer: dict) -> str | None:
    """What somebody should do on Seer now, or None if the question stands as it should."""
    decided = answer["final"]
    right = int(answer["reality_answer"], 16) if decided else TOO_SOON
    if standing.answer == right or (standing.answer is None and not decided):
        return None
    if standing.final and standing.answer != TOO_SOON:
        return "Too late: a wrong answer became final, and nobody can change it any more."
    if standing.final:
        return f"Reopen the question on Seer, which was settled as answered too soon, and answer {answer['answer']}."
    if decided:
        task = f"Answer {answer['answer']} on Seer."
    else:
        task = 'Mark the question "answered too soon" on Seer: somebody answered it, and the event isn\'t decided yet.'
    return f"{task} An answer becomes final 3.5 days after it was given."


if __name__ == "__main__":
    market, answer = (json.loads(Path(path).read_text()) for path in sys.argv[1:3])
    if task := what_to_do(standing_answer(market["question"]), answer):
        sys.exit(task)
