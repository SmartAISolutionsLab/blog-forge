import operator
from typing import Annotated, List, TypedDict, Literal

import yaml
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END

from agents.planner import planner_node
from agents.refiner import refiner_node
from agents.researcher import research_node
from agents.writer import writer_node
from utils.logger import get_logger

load_dotenv()

logger = get_logger("main")


class BlogState(TypedDict):
    title: str
    description: str
    research_notes: str
    outline: str
    draft: str
    # References accumulate across all searches (reducer merges lists)
    references: Annotated[List[dict], operator.add]
    # Feedback from refiner to writer on revision passes
    revision_notes: str
    # Tracks how many writer→refiner cycles have run
    iteration: int
    mode: Literal["workflow", "swarm"]


def build_forge(mode="workflow"):
    builder = StateGraph(BlogState)

    # Add Nodes
    builder.add_node("researcher", research_node)
    builder.add_node("planner", planner_node)
    builder.add_node("writer", writer_node)
    builder.add_node("refiner", refiner_node)

    if mode == "workflow":
        # LINEAR: Fixed path
        builder.add_edge(START, "researcher")
        builder.add_edge("researcher", "planner")
        builder.add_edge("planner", "writer")
        builder.add_edge("writer", "refiner")
        builder.add_edge("refiner", END)
    else:
        # SWARM: Entry point only. Agents decide the rest using Command(goto=...)
        builder.add_edge(START, "researcher")

    return builder.compile()


if __name__ == "__main__":
    with open("config/blog.yaml", "r") as f:
        blog_config = yaml.safe_load(f)

    mode = blog_config.get("mode", "swarm")
    title = blog_config["title"]
    description = blog_config.get("description", "")

    logger.info("Starting forge | mode=%s | title=%s", mode, title)
    forge = build_forge(mode=mode)
    config = {"title": title, "description": description, "mode": mode}
    for chunk in forge.stream(config):
        logger.debug("Stream chunk: %s", list(chunk.keys()))