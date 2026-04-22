"""
agents.py — All LangChain agents and chains for the JARVIS research pipeline.

Agents:
  • Search Agent  — finds top URLs via Tavily web_search tool.
  • Reader Agent  — extracts content from multiple URLs via load_urls tool.

Chains:
  • Writer Chain  — produces a structured report using RAG context.
  • Critic Chain  — scores the report 0–100 with detailed feedback.
"""

from langgraph.prebuilt import create_react_agent
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search, load_urls
from dotenv import load_dotenv
import os

load_dotenv()

# ── LLM ───────────────────────────────────────────────────────────────────────
llm = ChatGroq(
    model="openai/gpt-oss-20b",       # fast, capable Groq model
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY"),
)


SEARCH_SYSTEM_MSG = (
    "You are a professional AI research assistant. "
    "Use the web_search tool to find recent, reliable information on the given topic. "
    "Return a comprehensive summary of what you found including URLs."
)

READER_SYSTEM_MSG = (
    "You are a professional AI research assistant. "
    "Use the load_urls tool to extract and summarise content from the provided URLs. "
    "Return a thorough summary of the page content."
)


# ── 1. Search Agent ───────────────────────────────────────────────────────────

def build_search_agent():
    """Returns a langgraph CompiledGraph ReAct agent for web search."""
    return create_react_agent(
        model=llm,
        tools=[web_search],
        prompt=SEARCH_SYSTEM_MSG,
    )


# ── 2. Reader Agent ───────────────────────────────────────────────────────────

def build_reader_agent():
    """Returns a langgraph CompiledGraph ReAct agent for URL reading."""
    return create_react_agent(
        model=llm,
        tools=[load_urls],
        prompt=READER_SYSTEM_MSG,
    )


# ── 3. Writer Chain (RAG-aware) ────────────────────────────────────────────────

writer_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an expert research writer. Your reports are thorough, well-structured, "
        "factual and professionally written. Cite sources inline where relevant."
    )),
    ("human", """Write a detailed, well-formatted research report on the topic below.

Topic: {topic}

Retrieved Context (RAG – most relevant chunks from our knowledge base):
{rag_context}

Additional Research:
{research}

Structure the report EXACTLY as:
## Introduction
(2-3 paragraphs setting the scene)

## Key Insights
(Minimum 4 distinct, well-explained insights drawn from the research)

## Analysis
(Critical analysis connecting the insights; identify trends, contradictions, implications)

## Conclusion
(Crisp summary + forward-looking statement)

## Sources
(Bullet list of all URLs referenced — extract them from the research text)

Be detailed, factual and professional. Use **bold** for important terms."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()


# ── 4. Critic Chain (0–100 scoring) ───────────────────────────────────────────

critic_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a rigorous and fair research critic. "
        "You provide precise, constructive and actionable feedback."
    )),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this EXACT format:

---
**Quality Score: XX/100**

**Confidence Score: XX%**  (how confident you are in the accuracy of the information)

**Strengths:**
- (Strength 1 — be specific)
- (Strength 2)
- (Strength 3)

**Areas to Improve:**
- (Weakness 1 — with a concrete suggestion)
- (Weakness 2 — with a concrete suggestion)

**Suggested Additions:**
- (Topic/angle that is missing but would strengthen the report)

**One-line Verdict:**
(A single sharp sentence summarising the report's overall quality)
---"""),
])

critic_chain = critic_prompt | llm | StrOutputParser()