
import os
import asyncio
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(
    title="SKY AI AGENT",
    description="Advanced Multi-Agent AI System",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    + GEMINI_MODEL
    + ":generateContent"
)


class MissionRequest(BaseModel):
    task: str


async def ask_gemini(agent, instructions, memory):

    if not GEMINI_KEY:
        raise Exception("GEMINI_KEY is missing")

    prompt = f"""
You are {agent} of SKY AI AGENT.

YOUR RESPONSIBILITY:
{instructions}

USER'S ORIGINAL TASK:
{memory["task"]}

SHARED TEAM MEMORY:
{memory["history"]}

IMPORTANT:
- Use the previous agent's output.
- Do not ignore previous findings.
- Give accurate and useful results.
- Communicate in the same language as the user.
- Do not invent facts.
- Return a clear and complete response.
"""

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.5,
            "maxOutputTokens": 3000
        }
    }

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_KEY
    }

    async with httpx.AsyncClient(timeout=90) as client:

        response = await client.post(
            GEMINI_URL,
            headers=headers,
            json=payload
        )

        if response.status_code != 200:
            raise Exception(
                f"Gemini HTTP {response.status_code}: "
                f"{response.text[:1500]}"
            )

        data = response.json()

        candidates = data.get("candidates", [])

        if not candidates:
            raise Exception("Gemini returned no candidates")

        parts = candidates[0].get(
            "content", {}
        ).get("parts", [])

        answer = "\n".join(
            part.get("text", "")
            for part in parts
            if part.get("text")
        )

        if not answer:
            raise Exception("Gemini returned empty response")

        return answer


AGENT_INSTRUCTIONS = {
    "planner": """
You are the Planner Agent.
Analyze the user's task.
Break it into clear steps.
Identify the objectives and create an execution plan.
""",

    "researcher": """
You are the Researcher Agent.
Study the user's task using the Planner's plan.
Provide relevant information, facts and research.
Identify uncertainties and missing information.
""",

    "executor": """
You are the Executor Agent.
Use the Planner's plan and Researcher's findings.
Execute the requested task as far as your available capabilities allow.
Produce the actual requested output.
Never claim to have performed external actions that you did not perform.
""",

    "reviewer": """
You are the Reviewer Agent.
Review the Planner's plan, Researcher's findings
and Executor's final output.
Check accuracy, completeness, consistency and safety.
Correct mistakes where possible.
Deliver the final polished answer to the user.
"""
}


async def run_agent(name, memory):

    try:

        result = await ask_gemini(
            name,
            AGENT_INSTRUCTIONS[name],
            memory
        )

        memory["history"].append({
            "agent": name,
            "output": result
        })

        return {
            "provider": "Gemini",
            "response": result,
            "success": True,
            "error": None
        }

    except Exception as e:

        return {
            "provider": "Gemini",
            "response": "AI service unavailable.",
            "success": False,
            "error": str(e)
        }


@app.get("/")
async def home():

    return {
        "status": "online",
        "name": "SKY AI AGENT",
        "version": "2.0.0",
        "provider": "Google Gemini",
        "agents": list(AGENT_INSTRUCTIONS.keys())
    }


@app.get("/health")
async def health():

    return {
        "status": "healthy",
        "api_key_configured": bool(GEMINI_KEY),
        "model": GEMINI_MODEL,
        "provider": "Gemini"
    }


@app.post("/api/mission")
async def run_mission(request: MissionRequest):

    task = request.task.strip()

    if not task:
        raise HTTPException(
            status_code=400,
            detail="Task cannot be empty"
        )

    if not GEMINI_KEY:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_KEY is not configured"
        )

    memory = {
        "task": task,
        "history": []
    }

    agents = {}

    # STEP 1: PLANNER
    agents["planner"] = await run_agent(
        "planner", memory
    )

    if not agents["planner"]["success"]:
        return {
            "status": "failed",
            "mission": task,
            "agents": agents,
            "total_agents": 4,
            "successful_agents": 0,
            "final_answer": None
        }

    # STEP 2: RESEARCHER
    agents["researcher"] = await run_agent(
        "researcher", memory
    )

    if not agents["researcher"]["success"]:
        return {
            "status": "failed",
            "mission": task,
            "agents": agents,
            "total_agents": 4,
            "successful_agents": 1,
            "final_answer": None
        }

    # STEP 3: EXECUTOR
    agents["executor"] = await run_agent(
        "executor", memory
    )

    if not agents["executor"]["success"]:
        return {
            "status": "failed",
            "mission": task,
            "agents": agents,
            "total_agents": 4,
            "successful_agents": 2,
            "final_answer": None
        }

    # STEP 4: REVIEWER
    agents["reviewer"] = await run_agent(
        "reviewer", memory
    )

    successful = sum(
        1 for item in agents.values()
        if item["success"]
    )

    final_answer = (
        agents["reviewer"]["response"]
        if agents["reviewer"]["success"]
        else None
    )

    return {
        "status": (
            "success" if successful == 4 else "failed"
        ),
        "mission": task,
        "agents": agents,
        "total_agents": 4,
        "successful_agents": successful,
        "final_answer": final_answer,
        "workflow": [
            "Planner",
            "Researcher",
            "Executor",
            "Reviewer"
        ],
        "shared_memory": memory["history"]
    }
