import json
import os
import yaml
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.types import Command
from langgraph.graph import END
from utils.state_io import save_intermediate
from utils.logger import get_logger, log_handoff, log_agent_start

log = get_logger("refiner")


def refiner_node(state: Dict[str, Any]):
    """
    The Polisher: Evaluates the draft against quality criteria.
    - If quality is lacking and iterations remain, sends revision notes back to the Writer.
    - Once approved (or max iterations reached), polishes and saves the final post.
    """
    with open("config/prompts.yaml", 'r') as f:
        prompts = yaml.safe_load(f)

    config = prompts['refiner']
    max_iterations = int(config.get("max_iterations", 3))
    iteration = state.get("iteration", 1)
    llm = ChatOpenAI(model=config['model'], temperature=config['temperature'])

    log_agent_start(log, "Refiner", {
        "iteration": f"{iteration}/{max_iterations}",
        "mode": state.get("mode", ""),
    })

    # --- Step 1: Evaluate draft quality ---
    eval_prompt = ChatPromptTemplate.from_template(
        "System: {role}\n\n"
        "Draft:\n{draft}\n\n"
        "{task}"
    )
    eval_result = (eval_prompt | llm).invoke({
        "role": config['role'],
        "draft": state['draft'],
        "task": config['evaluation_task'],
    }).content

    # Parse the JSON decision from the LLM response
    decision = "approve"
    revision_notes = ""
    try:
        # Strip markdown code fences if present
        clean = eval_result.strip().strip("```json").strip("```").strip()
        parsed = json.loads(clean)
        decision = parsed.get("decision", "approve").strip().lower()
        revision_notes = parsed.get("revision_notes", "").strip()
    except (json.JSONDecodeError, AttributeError):
        log.warning("Could not parse evaluation JSON, defaulting to approve.")

    log.info("Evaluation result (iter %d/%d): %s", iteration, max_iterations, decision)

    # --- Step 2: Decide whether to loop or finalize ---
    if decision == "revise" and iteration < max_iterations:
        save_intermediate(state['title'], f"refiner_eval_iter{iteration}", {
            "iteration": iteration,
            "decision": decision,
            "revision_notes": revision_notes,
        })
        update_data = {"revision_notes": revision_notes}
        log_handoff(log, "Refiner", "Writer", {"revision_notes": revision_notes})
        if state.get("mode") == "swarm":
            return Command(update=update_data, goto="writer")
        return update_data

    # --- Step 3: Polish and finalize ---
    if decision == "revise":
        log.warning("Max iterations reached (%d), finalizing as-is.", max_iterations)

    polish_prompt = ChatPromptTemplate.from_template(
        "System: {role}\nGoal: {goal}\n\n"
        "Draft:\n{draft}\n\n"
        "{task}"
    )
    final_output = (polish_prompt | llm).invoke({
        "role": config['role'],
        "goal": config['goal'],
        "draft": state['draft'],
        "task": config['polish_task'],
    }).content

    # --- Save final output ---
    os.makedirs("output", exist_ok=True)
    safe_title = "".join([c if c.isalnum() else "_" for c in state['title']]).lower()
    filename = f"output/blog_{safe_title}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(final_output)

    save_intermediate(state['title'], "refiner_final", {
        "title": state['title'],
        "total_iterations": iteration,
        "output_file": filename,
        "draft": final_output,
    })

    log_handoff(log, "Refiner", "END", {"final_post": final_output})
    log.info("Forge complete: blog saved to %s (after %d iteration(s))", filename, iteration)

    update_data = {"draft": final_output}
    if state.get("mode") == "swarm":
        return Command(update=update_data, goto=END)

    return update_data
