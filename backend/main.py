
import os
import asyncio
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


app = FastAPI(title="SKY AI AGENT", version="2.0.0")


# API CONFIGURATION
GEMINI_KEY = os.getenv("GEMINI_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL", "gemini-3.5-flash-lite"
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL", "llama-3.3-70b-versatile"
)


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# REQUEST MODEL
class Mission(BaseModel):
    task: str = Field(min_length=1, max_length=10000)


# FOUR AI AGENTS
AGENTS = {
    "planner": (
        "You are SKY Planner AI. Analyze the user's mission "
        "and create a clear step-by-step plan."
    ),
    "researcher": (
        "You are SKY Researcher AI. Analyze the mission, "
        "identify important information and possible solutions. "
        "Do not invent facts."
    ),
    "executor": (
        "You are SKY Executor AI. Convert the mission into "
        "practical actions, instructions and implementation steps. "
        "Never claim an action was performed if it was not."
    ),
    "reviewer": (
        "You are SKY Reviewer AI. Review the proposed mission, "
        "identify errors, risks and improvements, and provide "
        "the final recommendation."
    ),
}


# GEMINI PROVIDER
async def ask_gemini(prompt: str, system: str) -> str:

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{GEMINI_MODEL}:generateContent"
    )

    params = {"key": GEMINI_KEY}

    payload = {
        "systemInstruction": {
            "parts": [{"text": system}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 2048
        }
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            url,
            params=params,
            json=payload
        )

        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates", [])

    if not candidates:
        raise ValueError("Gemini returned no response")

    parts = candidates[0].get("content", {}).get("parts", [])

    answer = "".join(
        part.get("text", "")
        for part in parts
        if part.get("text")
    )

    if not answer:
        raise ValueError("Gemini returned empty response")

    return answer


# GROQ FALLBACK PROVIDER
async def ask_groq(prompt: str, system: str) -> str:

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": system
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.4,
        "max_tokens": 2048
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            url,
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        data = response.json()

    answer = data["choices"][0]["message"]["content"]

    if not answer:
        raise ValueError("Groq returned empty response")

    return answer


# AI PROVIDER SELECTOR
async def ask_ai(prompt: str, system: str):

    errors = []

    if GEMINI_KEY:
        try:
            answer = await ask_gemini(prompt, system)

            return {
                "provider": "Gemini",
                "response": answer,
                "success": True
            }

        except Exception as error:
            errors.append(f"Gemini: {str(error)[:500]}")

    if GROQ_API_KEY:
        try:
            answer = await ask_groq(prompt, system)

            return {
                "provider": "Groq",
                "response": answer,
                "success": True
            }

        except Exception as error:
            errors.append(f"Groq: {str(error)[:500]}")

    return {
        "provider": None,
        "response": "AI service unavailable.",
        "success": False,
        "error": " | ".join(errors) if errors else
                 "No API key configured."
    }


# HOME ROUTE
@app.get("/")
async def home():

    return {
        "app": "SKY AI AGENT",
        "version": "2.0.0",
        "message": "SKY AI AGENT backend is running",
        "status": "online"
    }


# HEALTH CHECK
@app.get("/api/health")
async def health():

    return {
        "ok": True,
        "key_configured": bool(GEMINI_KEY or GROQ_API_KEY),
        "providers": {
            "gemini": bool(GEMINI_KEY),
            "groq": bool(GROQ_API_KEY)
        },
        "gemini_model": GEMINI_MODEL,
        "status": "online"
    }


# MAIN MISSION API
@app.post("/api/mission")
async def create_mission(mission: Mission):

    task = mission.task.strip()

    if not task:
        raise HTTPException(
            status_code=400,
            detail="Mission task cannot be empty"
        )

    if not GEMINI_KEY and not GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Configure GEMINI_KEY or GROQ_API_KEY"
        )

    async def execute_agent(name, instruction):

        result = await ask_ai(
            prompt=(
                f"User Mission:\n{task}\n\n"
                f"Provide your {name} analysis."
            ),
            system=instruction
        )

        return name, result

    # Run all four agents concurrently
    results = await asyncio.gather(
        *[
            execute_agent(name, instruction)
            for name, instruction in AGENTS.items()
        ]
    )

    agents = dict(results)

    successful = sum(
        1 for result in agents.values()
        if result["success"]
    )

    return {
        "status": "success" if successful == 4 else
                  "partial" if successful > 0 else "failed",
        "mission": task,
        "agents": agents,
        "total_agents": 4,
        "successful_agents": successful
    }


# SERVER CHECK
@app.get("/api")
async def api_info():

    return {
        "name": "SKY AI AGENT API",
        "available_routes": [
            "/",
            "/api",
            "/api/health",
            "/api/mission"
        ]
    }
