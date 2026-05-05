import yaml
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.types import Command
from utils.state_io import save_intermediate
from utils.logger import get_logger, log_handoff, log_agent_start

log = get_logger("planner")


def planner_node(state: Dict[str, Any]):
    """
    The Architect: Takes research notes and creates a deep-dive structured
    Markdown outline optimized for the blog title.
    """
    log_agent_start(log, "Planner", {"title": state.get("title", ""), "research_notes": state.get("research_notes", "")})

    with open("config/prompts.yaml", 'r') as f:
        prompts = yaml.safe_load(f)

    config = prompts['planner']
    llm = ChatOpenAI(model=config['model'], temperature=config['temperature'])

    planner_prompt = ChatPromptTemplate.from_template(
        "System: {role}\nGoal: {goal}\n\n"
        "Blog Title: {title}\n"
        "Blog Focus: {description}\n"
        "Research Brief:\n{research_notes}\n\n"
        "{task}"
    )

    planner_chain = planner_prompt | llm
    outline_result = planner_chain.invoke({
        "role": config['role'],
        "goal": config['goal'],
        "title": state['title'],
        "description": state.get("description", ""),
        "research_notes": state['research_notes'],
        "task": config['task'],
    }).content

    save_intermediate(state['title'], "planner", {
        "title": state['title'],
        "outline": outline_result,
    })

    update_data = {"outline": outline_result}

    log_handoff(log, "Planner", "Writer", {"outline": outline_result})

    if state.get("mode") == "swarm":
        return Command(update=update_data, goto="writer")

    return update_data