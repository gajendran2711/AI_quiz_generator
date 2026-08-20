"""
Core quiz logic: turn a topic into a prompt, turn the model's response
into a validated Quiz object, save/load it as JSON, and run it as an
interactive terminal quiz.
"""

import json
import random
import re
from dataclasses import asdict, dataclass, field
from typing import List


@dataclass
class Question:
    question: str
    options: List[str]
    correct_index: int
    explanation: str = ""


@dataclass
class Quiz:
    topic: str
    difficulty: str
    questions: List[Question] = field(default_factory=list)

    def to_dict(self):
        return {
            "topic": self.topic,
            "difficulty": self.difficulty,
            "questions": [asdict(q) for q in self.questions],
        }

    @classmethod
    def from_dict(cls, d):
        questions = [Question(**q) for q in d["questions"]]
        return cls(topic=d["topic"], difficulty=d.get("difficulty", "medium"), questions=questions)


PROMPT_TEMPLATE = """Generate a multiple-choice quiz on the topic: "{topic}".

Requirements:
- Exactly {num_questions} questions.
- Difficulty: {difficulty}.
- Each question has exactly 4 options.
- Exactly one option is correct.
- Include a one-sentence explanation for the correct answer.
- Cover distinct sub-aspects of the topic — don't repeat the same fact twice.

Respond with ONLY valid JSON, no markdown code fences, no commentary,
matching exactly this shape:
{{
  "questions": [
    {{
      "question": "string",
      "options": ["string", "string", "string", "string"],
      "correct_index": 0,
      "explanation": "string"
    }}
  ]
}}
"""


def build_prompt(topic: str, num_questions: int, difficulty: str) -> str:
    return PROMPT_TEMPLATE.format(topic=topic, num_questions=num_questions, difficulty=difficulty)


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_quiz_response(raw_text: str, topic: str, difficulty: str) -> Quiz:
    cleaned = _strip_code_fences(raw_text)
    if not cleaned.startswith("{"):
        # Some models wrap JSON in a sentence or two — grab the outer object.
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            cleaned = match.group(0)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON:\n{raw_text[:500]}") from e

    questions = []
    for i, q in enumerate(data.get("questions", [])):
        opts = q.get("options", [])
        if len(opts) < 2:
            continue
        idx = q.get("correct_index", 0)
        if not isinstance(idx, int) or not (0 <= idx < len(opts)):
            idx = 0
        questions.append(
            Question(
                question=q.get("question", f"Question {i + 1}"),
                options=opts,
                correct_index=idx,
                explanation=q.get("explanation", ""),
            )
        )

    if not questions:
        raise ValueError("No valid questions found in the model's response.")

    return Quiz(topic=topic, difficulty=difficulty, questions=questions)


# --- Minimal ANSI colors for a dark-terminal-friendly look, no extra deps ---
class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    MAGENTA = "\033[95m"
    DIM = "\033[2m"


def play_quiz(quiz: Quiz, shuffle: bool = True):
    questions = list(quiz.questions)
    if shuffle:
        random.shuffle(questions)

    score = 0
    print(f"\n{C.MAGENTA}{C.BOLD}>> QUIZ: {quiz.topic} [{quiz.difficulty}]{C.RESET}\n")

    for i, q in enumerate(questions, 1):
        print(f"{C.CYAN}Q{i}. {q.question}{C.RESET}")
        for j, opt in enumerate(q.options):
            print(f"   {C.DIM}{chr(65 + j)}){C.RESET} {opt}")

        raw_answer = input(f"{C.YELLOW}Your answer: {C.RESET}").strip().upper()
        chosen_index = ord(raw_answer[0]) - 65 if raw_answer[:1].isalpha() else -1

        if chosen_index == q.correct_index:
            print(f"{C.GREEN}Correct!{C.RESET}")
            score += 1
        else:
            correct_letter = chr(65 + q.correct_index)
            print(f"{C.RED}Wrong.{C.RESET} Correct answer: {correct_letter}) {q.options[q.correct_index]}")

        if q.explanation:
            print(f"{C.DIM}-> {q.explanation}{C.RESET}")
        print()

    pct = round(100 * score / len(questions))
    print(f"{C.BOLD}Score: {score}/{len(questions)} ({pct}%){C.RESET}\n")
    return score, len(questions)
