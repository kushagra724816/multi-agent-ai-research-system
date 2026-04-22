"""
pipeline.py — JARVIS research pipeline orchestrator.

Upgraded pipeline:
  Step 1 · Search Agent    → Tavily web search (top 5 results + URLs)
  Step 2 · Reader Agent    → WebBaseLoader for 3–5 top URLs
  Step 3 · RAG Store       → Embed chunks → Pinecone
  Step 4 · RAG Retrieve    → Pull most relevant context for the topic
  Step 5 · Writer Chain    → Draft structured report with RAG context
  Step 6 · Critic Chain    → Score + review the report (0–100)
  Step 7 · Memory Save     → Persist session to disk for next run
"""

from __future__ import annotations

import re
from typing import Callable

from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain
from rag import save_session_memory, load_session_memory
from pinecone_store import PineconeRAGStore
from tools import extract_urls_from_text


# ── URL extractor ─────────────────────────────────────────────────────────────

def _extract_urls(text: str, n: int = 5) -> list[str]:
    return extract_urls_from_text(text, max_urls=n)


# ── Main pipeline ─────────────────────────────────────────────────────────────

def run_research_pipeline(
    topic: str,
    log: Callable[[str], None] = print,
) -> dict:
    """
    Run the full JARVIS research pipeline.

    Parameters
    ----------
    topic : str
        The research topic entered by the user.
    log : callable
        A function that accepts a string message — lets the caller
        (CLI or Streamlit) decide how to surface progress messages.

    Returns
    -------
    dict with keys:
        search_results, urls, scraped_content, rag_context,
        report, feedback, sources, past_sessions
    """
    state: dict = {}

    # ── STEP 0 · Check Vector Database ───────────────────────────────────────
    log("\n[Step 0] 🧠 Checking Vector Database for existing knowledge…")
    try:
        rag_store = PineconeRAGStore()
        rag_ctx, found = rag_store.query_context(query=topic, top_k=3, threshold=0.85)
        if found:
            log(f"   → Found existing context in database. Will supplement with fresh search.")
            state["rag_context"] = rag_ctx
        else:
            log("   → No sufficient details in database. Proceeding to fresh search.")
            state["rag_context"] = ""
    except Exception as e:
        log(f"   ⚠ Pinecone RAG check failed: {e}")
        state["rag_context"] = ""

    # ── STEP 1 · Search ───────────────────────────────────────────────────────
    log("\n[Step 1] 🔍 Search Agent gathering fresh results…")
    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })
    state["search_results"] = search_result["messages"][-1].content if "messages" in search_result else ""
    log(f"   → {len(state['search_results'])} chars of search content retrieved.")

    # ── STEP 2 · Read multiple URLs ───────────────────────────────────────────
    log("\n[Step 2] 🌐 Reader Agent loading top URLs with WebBaseLoader…")
    urls = _extract_urls(state["search_results"], n=3)
    state["urls"] = urls
    log(f"   → Found {len(urls)} URLs: {urls}")

    if urls:
        urls_str = ", ".join(urls)
        reader_agent = build_reader_agent()
        reader_result = reader_agent.invoke({
            "messages": [("user", (
                f"Load and extract content from the following URLs (comma-separated): {urls_str}\n"
                f"These pages are about the topic: {topic}"
            ))]
        })
        state["scraped_content"] = reader_result["messages"][-1].content if "messages" in reader_result else ""
    else:
        log("   ⚠ No URLs extracted — using search results as fallback.")
        state["scraped_content"] = state["search_results"]

    log(f"   → {len(state['scraped_content'])} chars of page content loaded.")

    # ── STEP 3 · Embed & store in Pinecone ───────────────────────────────────
    log("\n[Step 3] 🧠 Updating Pinecone with fresh content…")
    try:
        total_chunks = 0
        # Store scraped content
        if state.get("scraped_content"):
            chunks_stored = rag_store.store_content(
                text=state["scraped_content"], 
                metadata={"url": "reader-agent-extract", "title": topic}
            )
            total_chunks += chunks_stored
                
        # Also store raw search results
        if state.get("search_results"):
            chunks_stored = rag_store.store_content(
                text=state["search_results"],
                metadata={"url": "tavily-search", "title": f"Search results: {topic}"}
            )
            total_chunks += chunks_stored
            
        log(f"   → Stored {total_chunks} fresh chunks in Pinecone.")
        
        # Retrieve final merged context for writer
        rag_ctx, _ = rag_store.query_context(query=topic, top_k=5)
        state["rag_context"] = rag_ctx
        log(f"   → Final RAG context prepared.")
        
    except Exception as e:
        log(f"   ⚠ Pinecone RAG step failed ({e}). Using raw research text.")
        state["rag_context"] = (state.get("rag_context", "") + "\n" + (state.get("scraped_content", "") or state.get("search_results", ""))).strip()

    # ── STEP 4 · Write report ─────────────────────────────────────────────────
    log("\n[Step 4] ✍️ Writer Chain drafting the research report…")
    research_combined = (
        f"SEARCH RESULTS:\n{state['search_results']}\n\n"
        f"SCRAPED PAGE CONTENT:\n{state['scraped_content']}"
    )
    state["report"] = writer_chain.invoke({
        "topic": topic,
        "rag_context": state["rag_context"],
        "research": research_combined,
    })
    log(f"   → Report generated ({len(state['report'])} chars).")

    # ── STEP 5 · Critic review ────────────────────────────────────────────────
    log("\n[Step 5] 🧐 Critic Chain reviewing and scoring the report…")
    state["feedback"] = critic_chain.invoke({"report": state["report"]})
    log(f"   → Feedback complete.")

    # ── STEP 6 · Sources ──────────────────────────────────────────────────────
    state["sources"] = urls

    # ── STEP 7 · Persist session memory ──────────────────────────────────────
    log("\n[Step 7] 💾 Saving session to memory…")
    try:
        save_session_memory(
            topic=topic,
            report=state["report"],
            feedback=state["feedback"],
            sources=urls,
        )
        state["past_sessions"] = load_session_memory()
        log(f"   → Memory saved. Total sessions: {len(state['past_sessions'])}")
    except Exception as e:
        log(f"   ⚠ Memory save failed: {e}")
        state["past_sessions"] = []

    return state


# ── CLI entry point ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    topic = input("\nEnter a research topic: ").strip()
    if not topic:
        print("No topic entered — exiting.")
    else:
        result = run_research_pipeline(topic)
        print("\n" + "=" * 60)
        print("FINAL REPORT")
        print("=" * 60)
        print(result["report"])
        print("\n" + "=" * 60)
        print("CRITIC FEEDBACK")
        print("=" * 60)
        print(result["feedback"])