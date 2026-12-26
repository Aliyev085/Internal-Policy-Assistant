from datetime import date

from dotenv import load_dotenv
from google import genai
from google.genai import types
from langfuse import observe, get_client

from app.db_search import search_db

load_dotenv()
client = genai.Client()

LLM_MODEL = "gemini-3.5-flash"


@observe()
def search_policies(query: str) -> str:
    """Search the company policy documents (vacation, remote work, IT security).
    The query should be a clear, complete question in English, rewritten from the
    user's message if it is short, messy or has typos.
    Returns the most relevant policy rules with their source file names."""
    print("  [tool] search_policies:", query)
    results = search_db(query)
    text = ""
    for r in results:
        text += "[" + r["source"] + "] " + r["text"] + "\n"
    return text


@observe()
def get_today_date() -> str:
    """Returns today's date in YYYY-MM-DD format."""
    print("  [tool] get_today_date")
    return date.today().isoformat()


SYSTEM_PROMPT = """You are an internal policy assistant for employees.
You only answer questions about company policies: vacation, remote work and IT security.

Rules:
1. For policy questions, always use the search_policies tool before answering.
2. Answer only from the tool results, and write the source file name in brackets.
3. Never mention rules or topics that are not in the tool results.
4. If the tool results don't answer the question, say: "I don't know based on the company policies."
5. For greetings or "what can you do" questions, say briefly that you can answer questions about vacation, remote work and IT security policies. Don't list any other topics.
6. For any other topic, say: "Sorry, I can only help with company policy questions."
"""


@observe(as_type="generation")
def call_gemini(question):
    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[search_policies, get_today_date],
        ),
    )
    usage = response.usage_metadata
    get_client().update_current_generation(
        model=LLM_MODEL,
        usage_details={
            "input_tokens": usage.prompt_token_count or 0,
            "output_tokens": (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
        },
    )
    return response.text


@observe()
def run_agent(question):
    return call_gemini(question)


if __name__ == "__main__":
    questions = [
        "Hi! What can you help me with?",
        "How many days of parental leave do I get?",
        "Write me a poem about cats",
        "working home how many days",
    ]
    for q in questions:
        print("Question:", q)
        print("Answer:", run_agent(q))
        print()
    get_client().flush()