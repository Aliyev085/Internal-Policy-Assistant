import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors
from app.db_search import search_db
load_dotenv()
client = genai.Client()

LLM_MODEL = "gemini-3.5-flash"


def build_prompt(question, top_results):
    context = ""
    for r in top_results:
        context += "[" + r["source"] + "] " + r["text"] + "\n"

    prompt = f"""You are an internal policy assistant for employees.
Answer the question using ONLY the context below.
After the answer, write the source file name in brackets.
If the answer is not in the context, say: "I don't know based on the company policies."

Context:
{context}
Question: {question}
Answer:"""
    return prompt


def generate_with_retry(prompt, retries=3):
    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=LLM_MODEL,
                contents=prompt
            )
            return response.text
        except errors.ServerError:
            print("Gemini is busy, waiting 10 seconds... (attempt", attempt + 1, "of", retries, ")")
            time.sleep(10)
    return "Error: the model is unavailable right now. Please try again later."


def answer_question(question):
    top_results = search_db(question)
    prompt = build_prompt(question, top_results)
    return generate_with_retry(prompt)


if __name__ == "__main__":
    question = "How many days can I work from home?"
    print("Question:", question)
    print("Answer:", answer_question(question))