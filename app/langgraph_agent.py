import os
from datetime import date
from typing import Literal

from dotenv import load_dotenv
from langchain.messages import HumanMessage, SystemMessage, ToolMessage
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, MessagesState, START, END

from app.db_search import search_db

load_dotenv()

LLM_MODEL = "gemini-3.5-flash"


# ---------- 1. Tools ----------

@tool
def search_policies(query: str) -> str:
    """Search the company policy documents (vacation, remote work, IT security).
    The query should be a clear, complete question in English, rewritten from the
    user's message if it is short, messy or has typos.
    Returns the most relevant policy rules with their source file names."""
    results = search_db(query)
    text = ""
    for r in results:
        text += "[" + r["source"] + "] " + r["text"] + "\n"
    return text


@tool
def get_today_date() -> str:
    """Returns today's date in YYYY-MM-DD format."""
    return date.today().isoformat()


tools = [search_policies, get_today_date]
tools_by_name = {t.name: t for t in tools}


# ---------- 2. Model with tools ----------

model = ChatGoogleGenerativeAI(
    model=LLM_MODEL,
    google_api_key=os.getenv("GEMINI_API_KEY"),
).bind_tools(tools)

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


# ---------- 3. Nodes ----------

def llm_node(state: MessagesState):
    reply = model.invoke([SystemMessage(content=SYSTEM_PROMPT)] + state["messages"])
    return {"messages": [reply]}


def tool_node(state: MessagesState):
    results = []
    for call in state["messages"][-1].tool_calls:
        print("  [tool]", call["name"], call["args"])
        output = tools_by_name[call["name"]].invoke(call["args"])
        results.append(ToolMessage(content=str(output), tool_call_id=call["id"]))
    return {"messages": results}

checker_model = ChatGoogleGenerativeAI(
    model=LLM_MODEL,
    google_api_key=os.getenv("GEMINI_API_KEY"),
)

CHECKER_PROMPT = """You are a strict fact checker for a company policy assistant.
You get the tool results (the only allowed facts) and a draft answer.
Remove any sentence from the draft that is not supported by the tool results.
Simple calculations from the facts (like counting days to a date) are allowed.
Keep the source file names in brackets.
If nothing is left, reply: "I don't know based on the company policies."
Reply with the final answer only."""


def checker_node(state: MessagesState):
    tool_results = ""
    for m in state["messages"]:
        if isinstance(m, ToolMessage):
            tool_results += str(m.content) + "\n"

    if tool_results == "":
        return {"messages": []}

    draft = state["messages"][-1].text
    print("  [checker] draft:", draft)
    reply = checker_model.invoke([
        SystemMessage(content=CHECKER_PROMPT),
        HumanMessage(content="Tool results:\n" + tool_results + "\nDraft answer:\n" + draft),
    ])
    return {"messages": [reply]}


# ---------- 4. Edge decision ----------

# def should_continue(state: MessagesState) -> Literal["tool_node", END]:
#     if state["messages"][-1].tool_calls:
#         return "tool_node"
#     return END

def should_continue(state: MessagesState) -> Literal["tool_node", "checker_node"]:
    if state["messages"][-1].tool_calls:
        return "tool_node"
    return "checker_node"


# ---------- 5. Build the graph ----------

# builder = StateGraph(MessagesState)
# builder.add_node("llm_node", llm_node)
# builder.add_node("tool_node", tool_node)
# builder.add_edge(START, "llm_node")
# builder.add_conditional_edges("llm_node", should_continue, ["tool_node", END])
# builder.add_edge("tool_node", "llm_node")
# agent = builder.compile()

builder = StateGraph(MessagesState)
builder.add_node("llm_node", llm_node)
builder.add_node("tool_node", tool_node)
builder.add_node("checker_node", checker_node)
builder.add_edge(START, "llm_node")
builder.add_conditional_edges("llm_node", should_continue, ["tool_node", "checker_node"])
builder.add_edge("tool_node", "llm_node")
builder.add_edge("checker_node", END)
agent = builder.compile()


def run_agent(question):
    result = agent.invoke({"messages": [HumanMessage(content=question)]})
    return result["messages"][-1].text


if __name__ == "__main__":
    questions = [
        "working home how many days",
        "How many days do I have left to use my carried-over vacation days?",
        "Write me a poem about cats",
    ]
    for q in questions:
        print("Question:", q)
        print("Answer:", run_agent(q))
        print()