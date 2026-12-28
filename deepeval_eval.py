import json
import os

from dotenv import load_dotenv
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from deepeval.models import GeminiModel
from deepeval.test_case import LLMTestCase

from app.db_search import search_db
from app.rag import build_prompt, generate_with_retry

load_dotenv()

judge = GeminiModel(
    model="gemini-3.5-flash",
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0,
)

faithfulness = FaithfulnessMetric(model=judge, threshold=0.7, penalize_ambiguous_claims=True)
relevancy = AnswerRelevancyMetric(model=judge, threshold=0.7)


def to_context(top_results):
    return ["[" + r["source"] + "] " + r["text"] for r in top_results]


def grade(question, answer, chunks):
    case = LLMTestCase(
        input=question,
        actual_output=answer,
        retrieval_context=chunks,
    )
    faithfulness.measure(case)
    relevancy.measure(case)
    print("Question:", question)
    print("Answer:  ", answer.strip())
    print("  faithfulness:", round(faithfulness.score, 2), "-", faithfulness.reason)
    print("  relevancy:   ", round(relevancy.score, 2), "-", relevancy.reason)
    print()
    return faithfulness.score, relevancy.score


def run():
    with open("eval/eval_questions.json", encoding="utf-8") as f:
        tests = json.load(f)
    tests = [t for t in tests if t["source"] is not None][:5]

    faith_scores = []
    rel_scores = []
    for t in tests:
        top_results = search_db(t["question"])
        chunks = to_context(top_results)
        answer = generate_with_retry(build_prompt(t["question"], top_results))
        f_score, r_score = grade(t["question"], answer, chunks)
        faith_scores.append(f_score)
        rel_scores.append(r_score)

    print("Average faithfulness:", round(sum(faith_scores) / len(faith_scores), 2))
    print("Average relevancy:   ", round(sum(rel_scores) / len(rel_scores), 2))

    print("\n--- Sanity check: a fake hallucinated answer ---")
    question = "How many days can I work from home?"
    chunks = to_context(search_db(question))
    fake = "You can work from home 5 days per week, and the company gives you a free laptop."
    grade(question, fake, chunks)


if __name__ == "__main__":
    run()