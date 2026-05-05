import json
import os
from typing import Optional

from utils.logger import get_logger

log = get_logger("state_io")


def _safe_title(title: str) -> str:
    return "".join([c if c.isalnum() else "_" for c in title]).lower()


def save_intermediate(title: str, agent_name: str, data: dict) -> str:
    """
    Saves agent output to intermediate/<safe_title>_<agent_name>.json.
    Returns the path of the saved file.
    """
    os.makedirs("intermediate", exist_ok=True)
    path = f"intermediate/{_safe_title(title)}_{agent_name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    log.debug("Saved intermediate: %s", path)
    return path


def load_intermediate(title: str, agent_name: str) -> Optional[dict]:
    """
    Loads a previously saved intermediate JSON for the given title and agent.
    Returns None if the file does not exist.
    """
    path = f"intermediate/{_safe_title(title)}_{agent_name}.json"
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
