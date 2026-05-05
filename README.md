# ⚒️ Blog Forge

**Blog Forge** is an advanced, multi-agentic AI system built with **LangGraph** designed to transform a single topic into a high-quality, research-backed blog post. It utilizes an autonomous "Forge" workflow where specialized agents collaborate to research, plan, write, and refine content.

## 🚀 Overview

Unlike simple prompt-to-text scripts, Blog Forge treats content creation as an industrial process. It supports two distinct operational modes:
- **Workflow Mode:** A disciplined, sequential assembly line (Research → Plan → Write → Refine).
- **Swarm Mode:** A dynamic, handoff-based environment where agents autonomously decide the next best step.

## 🏗️ Project Structure

```text
blog-forge/
├── agents/             # Autonomous AI specialists
│   ├── researcher.py   # Web-searching and fact-gathering
│   ├── planner.py      # SEO and structural outlining
│   ├── writer.py       # Creative prose and drafting
│   └── refiner.py      # Fact-checking and tonal editing
├── tools/              # External integrations
│   └── search_tool.py  # Tavily/Google Search API wrapper
├── config/             # Agent personalities and prompts
│   └── prompts.yaml    
├── output/               # Final generated Markdown articles
├── .env                # API Keys (OpenAI, Tavily)
├── main.py             # System Orchestrator (LangGraph)
├── requirements.txt    # Project dependencies
└── README.md
```

## 🛠️ Features

- **Agentic Orchestration:** Powered by **LangGraph** for resilient state management and "Time Travel" debugging.
- **Dual-Mode Execution:** Toggle between linear pipelines and autonomous swarms in `main.py`.
- **Deep Research:** Integration with search tools ensures content is grounded in real-time data.
- **Human-in-the-Loop:** Optional checkpoints to approve outlines before the writing phase begins.

## 🚦 Getting Started

### 1. Prerequisites
- Python 3.10+
- OpenAI API Key
- Tavily API Key (for real-time research)

### 2. Environment Setup (Conda)
We recommend using Conda to manage your dependencies:

```bash
# Create the environment
conda create -n blog-forge-env python=3.10 -y

# Activate the environment
conda activate blog-forge-env

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration
Create a `.env` file in the root directory:
```env
OPENAI_API_KEY=your_openai_key_here
TAVILY_API_KEY=your_tavily_key_here
```

### 4. Running the Forge
```bash
python main.py
```

## 🧠 The Agentic Workflow

1.  **The Miner (Researcher):** Scours the web for statistics, news, and facts.
2.  **The Architect (Planner):** Structures the information into a logical, SEO-friendly outline.
3.  **The Smith (Writer):** Forges the raw data into compelling narrative prose.
4.  **The Polisher (Refiner):** Ensures the final product meets high-quality editorial standards.

## 📄 License
This project is licensed under the MIT License.