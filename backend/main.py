
import os
import asyncio
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="SKY AI AGENT")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)


class MissionRequest(BaseModel):
    task: str


async def ask_gemini(agent_name: str, task: str):
    if not GEMINI_KEY:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_KEY is not configured."
        )

    prompt = f"""
You are the {agent_name} AI agent of SKY AI AGENT.

Your mission:
{task}

Respond clearly and professionally.
"""

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1500
        }
    }

    headers = {
        "x-goog-api-key": GEMINI_KEY,
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            GEMINI_URL,
            headers=headers,
            json=payload
        )

    if response.status_code != 200:
        raise Exception(
            f"Gemini HTTP {response.status_code}: {response.text[:1000]}"
        )

    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


async def run_agent(name: str, task: str):
    try:
        result = await ask_gemini(name, task)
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
        "provider": "Google Gemini"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "provider": "Gemini",
        "api_key_configured": bool(GEMINI_KEY)
    }


@app.post("/api/mission")
async def run_mission(request: MissionRequest):

    if not request.task.strip():
        raise HTTPException(
            status_code=400,
            detail="Task cannot be empty."
        )

    agent_names = [
        "planner",
        "researcher",
        "executor",
        "reviewer"
    ]

    results = await asyncio.gather(
        *[
            run_agent(name, request.task)
            for name in agent_names
        ]
    )

    agents = dict(zip(agent_names, results))

    successful = sum(
        1 for result in results if result["success"]
    )

    return {
        "status": "success" if successful == 4 else "failed",
        "mission": request.task,
        "agents": agents,
        "total_agents": 4,
        "successful_agents": successful
    }
