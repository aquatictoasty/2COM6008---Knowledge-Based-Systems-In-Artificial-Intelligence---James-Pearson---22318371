"""runs the home internet diagnosis with adaptive question pruning."""

from facts import new_facts
from questions import QUESTIONS, apply_answer
from engine import run_inference, question_is_relevant
from explain import explain_results


def ask_question(question):
    print("[" + question["id"] + "] " + question["prompt"])
    print(question["reason"])

    for number, option in enumerate(question["options"], 1):
        print("  " + str(number) + ". " + option)

    while True:
        answer = input("Choose an option: ").strip()
        if answer.isdigit():
            position = int(answer) - 1
            if 0 <= position < len(question["options"]):
                return question["options"][position]
        print("Please enter one of the option numbers.")


def run_session():
    facts = new_facts()
    print("Home Internet Fault Diagnosis")
    print("Answer the questions using the information you have.\n")

    for question in QUESTIONS:
        if not question_is_relevant(question, facts):
            print("[" + question["id"] + "] Skipped — not relevant given current answers.\n")
            continue
        answer = ask_question(question)
        apply_answer(facts, question["id"], answer)
        print()

    results = run_inference(facts)
    print("=" * 55)
    print(explain_results(results))
    return facts, results


if __name__ == "__main__":
    run_session()
