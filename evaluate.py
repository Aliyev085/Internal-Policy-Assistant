import json
import time
from app.rag import answer_question
from app.db_search import search_db


def run_evaluation():
    with open("eval/eval_questions.json", encoding="utf-8") as f:
        tests = json.load(f)

    answer_correct = 0
    retrieval_correct = 0
    retrieval_total = 0

    for test in tests:
        question = test["question"]
        expected = test["expected"]
        source = test["source"]

        answer = answer_question(question)
        clean_answer = answer.replace("’", "'").lower()

        is_correct = expected.lower() in clean_answer
        if is_correct:
            answer_correct += 1

        if source is not None:
            retrieval_total += 1
            top_results = search_db(question)
            found_sources = []
            for r in top_results:
                found_sources.append(r["source"])
            if source in found_sources:
                retrieval_correct += 1

        if is_correct:
            print("PASS |", question)
        else:
            print("FAIL |", question)
        print("     ->", answer.strip())

        time.sleep(2)

    print()
    print("Answer accuracy:", answer_correct, "/", len(tests))
    print("Retrieval hit rate:", retrieval_correct, "/", retrieval_total)


if __name__ == "__main__":
    run_evaluation()