import yaml
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.types import Command
from tools.search_tool import web_search_with_refs
from utils.state_io import save_intermediate
from utils.logger import get_logger, log_handoff, log_agent_start

log = get_logger("researcher")


def research_node(state: Dict[str, Any]):
    """
    The Miner: Brainstorms search needs, executes multiple targeted web searches,
    and synthesizes findings into a rich research brief.
    """
    log_agent_start(log, "Researcher", {"title": state.get("title", ""), "mode": state.get("mode", "")})

    with open("config/prompts.yaml", 'r') as f:
        prompts = yaml.safe_load(f)

    config = prompts['researcher']
    llm = ChatOpenAI(model=config['model'], temperature=config['temperature'])

    # 1. Brainstorm research needs from the title
    brainstorm_prompt = ChatPromptTemplate.from_template(
        "System: {role}\n"
        "Title: {title}\n"
        "Blog Focus: {description}\n\n"
        "{task}"
    )
    brainstorm_chain = brainstorm_prompt | llm
    needs = brainstorm_chain.invoke({
        "role": config['role'],
        "title": state['title'],
        "description": state.get("description", ""),
        "task": config['brainstorm_task'],
    }).content
    # 2. Generate 3 targeted search queries from the brainstormed needs
    query_prompt = ChatPromptTemplate.from_template(
        "{task}\n\nResearch needs:\n{needs}"
    )
    query_chain = query_prompt | llm
    queries_raw = query_chain.invoke({
        "task": config['query_task'],
        "needs": needs,
    }).content

    # Parse numbered list into individual query strings
    queries = []
    for line in queries_raw.splitlines():
        line = line.strip()
        if line and line[0].isdigit():
            query = line.lstrip("0123456789.).> ").strip()
            if query:
                queries.append(query)

    if not queries:
        queries = [queries_raw.strip()]

    # 3. Execute each search, collect content and references
    combined_results = []
    all_references = []

    for i, query in enumerate(queries[:3], start=1):
        log.info("Running search %d/%d: %s", i, min(len(queries), 3), query)
        content, refs = web_search_with_refs(query)
        combined_results.append(f"### Search {i}: {query}\n\n{content}")
        all_references.extend(refs)

    # Deduplicate references by URL
    seen_urls = set()
    unique_references = []
    for ref in all_references:
        if ref["url"] not in seen_urls:
            seen_urls.add(ref["url"])
            unique_references.append(ref)

    all_results = "\n\n---\n\n".join(combined_results)

    # 4. Synthesize all results into a rich research brief
    summarize_prompt = ChatPromptTemplate.from_template(
        "System: {role}\nGoal: {goal}\n\n"
        "Title: {title}\n"
        "Blog Focus: {description}\n"
        "Search Results:\n{results}\n\n"
        "{task}"
    )
    summarize_chain = summarize_prompt | llm
    research_summary = summarize_chain.invoke({
        "role": config['role'],
        "goal": config['goal'],
        "title": state['title'],
        "description": state.get("description", ""),
        "results": all_results,
        "task": config['summarize_task'],
    }).content

    # 5. Save intermediate output
    save_intermediate(state['title'], "researcher", {
        "title": state['title'],
        "research_notes": research_summary,
        "references": unique_references,
    })

    update_data = {
        "research_notes": research_summary,
        "references": unique_references,
    }

    log_handoff(log, "Researcher", "Planner", {
        "research_notes": research_summary,
        "references": f"{len(unique_references)} URLs collected",
    })

    if state.get("mode") == "swarm":
        return Command(update=update_data, goto="planner")

    return update_data
