from dotenv import load_dotenv
from google import genai
from chunking import create_chunks
from search import embed_texts, search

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


def answer_question(question, chunks, chunk_vectors):
    top_results = search(question, chunks, chunk_vectors)
    prompt = build_prompt(question, top_results)
    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt
    )
    return response.text


if __name__ == "__main__":
    chunks = create_chunks()
    texts = []
    for chunk in chunks:
        texts.append(chunk["text"])
    chunk_vectors = embed_texts(texts)

    question = "How many days of parental leave do I get?"
    print("Question:", question)
    print("Answer:", answer_question(question, chunks, chunk_vectors))