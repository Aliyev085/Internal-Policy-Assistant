from fastapi import FastAPI
from pydantic import BaseModel
from app.rag import answer_question
app = FastAPI(title="Internal Policy Assistant")


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(body: Question):
    answer = answer_question(body.question)
    return {"question": body.question, "answer": answer}