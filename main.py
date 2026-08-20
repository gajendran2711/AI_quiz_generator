#!/usr/bin/env python3
"""
AI Quiz Generator — CLI
Generates multiple-choice quizzes from a topic using either OpenRouter
(free-tier models) or the Gemini API, then optionally lets you take the
quiz right there in the terminal.

Usage:
    python main.py -t "Operating Systems" -n 5 -d medium --backend gemini --play
    python main.py -t "React Hooks" -o react_quiz.json
    python main.py --load react_quiz.json --play
"""

import argparse
import json
import sys

from config import CONFIG
from providers import ProviderError, get_provider
from quiz import C, Quiz, build_prompt, parse_quiz_response, play_quiz


def generate(args) -> Quiz:
    provider = get_provider(args.backend, CONFIG)
    prompt = build_prompt(args.topic, args.num, args.difficulty)

    print(
        f"{C.DIM}Generating {args.num} {args.difficulty} questions on "
        f"'{args.topic}' via {args.backend}...{C.RESET}"
    )
    raw = provider.generate(prompt)
    quiz = parse_quiz_response(raw, args.topic, args.difficulty)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(quiz.to_dict(), f, indent=2)
        print(f"{C.GREEN}Saved quiz to {args.output}{C.RESET}")

    if args.play:
        play_quiz(quiz, shuffle=not args.no_shuffle)
    elif not args.output:
        print(json.dumps(quiz.to_dict(), indent=2))

    return quiz


def load_and_play(args):
    with open(args.load, "r", encoding="utf-8") as f:
        data = json.load(f)
    quiz = Quiz.from_dict(data)
    play_quiz(quiz, shuffle=not args.no_shuffle)


def main():
    parser = argparse.ArgumentParser(
        prog="quiz",
        description="AI-powered quiz generator (OpenRouter free models / Gemini API).",
    )
    parser.add_argument(
        "--backend", choices=["openrouter", "gemini"], default="openrouter",
        help="Which AI backend to use (default: openrouter)",
    )
    parser.add_argument("--topic", "-t", help="Topic to generate the quiz on")
    parser.add_argument("--num", "-n", type=int, default=5, help="Number of questions (default: 5)")
    parser.add_argument(
        "--difficulty", "-d", choices=["easy", "medium", "hard"], default="medium",
        help="Difficulty level (default: medium)",
    )
    parser.add_argument("--output", "-o", help="Save the generated quiz to a JSON file")
    parser.add_argument("--play", action="store_true", help="Take the quiz right after generating it")
    parser.add_argument("--no-shuffle", action="store_true", help="Keep question order as generated")
    parser.add_argument("--load", help="Load a previously saved quiz JSON and play it (skips generation)")

    args = parser.parse_args()

    try:
        if args.load:
            load_and_play(args)
            return
        if not args.topic:
            args.topic = input("Topic: ").strip()
        generate(args)
    except ProviderError as e:
        print(f"{C.RED}Backend error: {e}{C.RESET}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"{C.RED}{e}{C.RESET}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError as e:
        print(f"{C.RED}File not found: {e.filename}{C.RESET}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)


if __name__ == "__main__":
    main()
