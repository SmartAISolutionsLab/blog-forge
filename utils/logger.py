import logging
import sys

_AGENT_COLORS = {
    "researcher": "\033[36m",   # cyan
    "planner":    "\033[35m",   # magenta
    "writer":     "\033[33m",   # yellow
    "refiner":    "\033[32m",   # green
}
_RESET = "\033[0m"
_BOLD  = "\033[1m"
_DIM   = "\033[2m"


def _agent_color(name: str) -> str:
    return _AGENT_COLORS.get(name.lower(), "\033[37m")


def get_logger(name: str) -> logging.Logger:
    """
    Returns a logger with the given name.
    All loggers share the same root 'forge' handler configured on first call.
    """
    logger = logging.getLogger(f"forge.{name}")

    root = logging.getLogger("forge")
    if not root.handlers:
        root.setLevel(logging.DEBUG)

        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.DEBUG)

        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
            datefmt="%H:%M:%S",
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)

    return logger


def log_agent_start(logger: logging.Logger, agent: str, context: dict | None = None) -> None:
    """
    Logs a prominent banner when an agent begins its work.

    context is an optional dict of key/value pairs shown beneath the banner.
    Right border is intentionally omitted to avoid ANSI-width alignment issues.
    """
    color = _agent_color(agent)
    bar    = f"{color}{_BOLD}┌{'─' * 58}{_RESET}"
    label  = f"{color}{_BOLD}│  🤖  {agent.upper()}{_RESET}"
    foot   = f"{color}{_BOLD}└{'─' * 58}{_RESET}"

    logger.info(bar)
    logger.info(label)
    if context:
        for key, value in context.items():
            if isinstance(value, str) and len(value) > 60:
                value = value[:57] + "…"
            logger.info("%s│  %s%s: %s%s", color, _DIM, key, value, _RESET)
    logger.info(foot)


def log_handoff(logger: logging.Logger, sender: str, receiver: str, payload: dict) -> None:
    """
    Logs an agent-to-agent handoff with a visual arrow and payload summary.

    At INFO level a summary line is printed; at DEBUG level field previews follow.
    String values longer than 300 chars are truncated in the preview.
    """
    sc = _agent_color(sender)
    rc = _agent_color(receiver)

    summary_parts = []
    for key, value in payload.items():
        if isinstance(value, str):
            summary_parts.append(f"{key}: ~{len(value.split())} words")
        elif isinstance(value, list):
            summary_parts.append(f"{key}: {len(value)} items")
        else:
            summary_parts.append(f"{key}: {value}")

    arrow = f"{sc}{_BOLD}{sender}{_RESET} {_BOLD}──▶{_RESET} {rc}{_BOLD}{receiver}{_RESET}"
    logger.info("  📨  %s  [%s]", arrow, f"{_DIM}" + " | ".join(summary_parts) + _RESET)

    for key, value in payload.items():
        if isinstance(value, str) and value.strip():
            preview = value.strip().replace("\n", " ")
            if len(preview) > 300:
                preview = preview[:300] + "…"
            logger.debug("     %s%s:%s %s", _DIM, key, _RESET, preview)
        elif isinstance(value, list) and value:
            logger.debug("     %s%s[0]:%s %s", _DIM, key, _RESET, value[0])
