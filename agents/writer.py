import yaml
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.types import Command
from utils.state_io import save_intermediate
from utils.logger import get_logger, log_handoff, log_agent_start

log = get_logger("writer")


def _format_references(references: list) -> str:
    """Formats the references list into a Markdown numbered list string."""
    if not references:
        return "No references available."
    lines = [f"{i+1}. [{r['title']}]({r['url']})" for i, r in enumerate(references)]
    return "\n".join(lines)


def writer_node(state: Dict[str, Any]):
    """
    The Smith: Converts the outline and research into a comprehensive deep-dive
    blog post. On revision passes, incorporates feedback from the refiner.
    """
    with open("config/prompts.yaml", 'r') as f:
        prompts = yaml.safe_load(f)

    config = prompts['writer']
    llm = ChatOpenAI(model=config['model'], temperature=config['temperature'])

    iteration = state.get("iteration", 0) + 1
    revision_notes = state.get("revision_notes", "")
    references_md = _format_references(state.get("references", []))

    is_revision = bool(revision_notes and iteration > 1)

    log_agent_start(log, "Writer", {
        "iteration": iteration,
        "mode": state.get("mode", ""),
        "revision": "yes" if is_revision else "no",
    })

    style_guide = config.get('style_guide', '')

    if is_revision:
        log.info("Revision pass #%d", iteration)
        writer_prompt = ChatPromptTemplate.from_template(
            "System: {role}\nGoal: {goal}\n\n"
            "Style Guide (follow precisely):\n{style_guide}\n\n"
            "Title: {title}\n"
            "Blog Focus: {description}\n"
            "Original Outline:\n{outline}\n"
            "Research Context:\n{research_notes}\n"
            "Available References (use these in the ## References section):\n{references}\n\n"
            "Previous Draft:\n{draft}\n\n"
            "Editor Revision Notes:\n{revision_notes}\n\n"
            "{task}"
        )
        draft_result = (writer_prompt | llm).invoke({
            "role": config['role'],
            "goal": config['goal'],
            "style_guide": style_guide,
            "title": state['title'],
            "description": state.get("description", ""),
            "outline": state['outline'],
            "research_notes": state['research_notes'],
            "references": references_md,
            "draft": state['draft'],
            "revision_notes": revision_notes,
            "task": config['revision_task'],
        }).content
    else:
        log.info("Writing first draft")
        writer_prompt = ChatPromptTemplate.from_template(
            "System: {role}\nGoal: {goal}\n\n"
            "Style Guide (follow precisely):\n{style_guide}\n\n"
            "Title: {title}\n"
            "Blog Focus: {description}\n"
            "Outline:\n{outline}\n"
            "Research Context:\n{research_notes}\n"
            "Available References (include ALL of these in a ## References section at the end):\n{references}\n\n"
            "{task}"
        )
        draft_result = (writer_prompt | llm).invoke({
            "role": config['role'],
            "goal": config['goal'],
            "style_guide": style_guide,
            "title": state['title'],
            "description": state.get("description", ""),
            "outline": state['outline'],
            "research_notes": state['research_notes'],
            "references": references_md,
            "task": config['task'],
        }).content

    save_intermediate(state['title'], f"writer_iter{iteration}", {
        "title": state['title'],
        "iteration": iteration,
        "revision_notes": revision_notes,
        "draft": draft_result,
    })

    update_data = {"draft": draft_result, "iteration": iteration, "revision_notes": ""}

    log_handoff(log, "Writer", "Refiner", {
        "draft (iter {})".format(iteration): draft_result,
    })

    if state.get("mode") == "swarm":
        return Command(update=update_data, goto="refiner")

    return update_data
