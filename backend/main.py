
import os
import asyncio
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="SKY AI AGENT", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


class Mission(BaseModel):
    task: str


async def ask_gemini(role, instruction, task, context=""):
    if not GEMINI_KEY:
        raise Exception("Gemini key missing")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"models/{GEMINI_MODEL}:generateContent"
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": f"You are SKY AI {role}. {instruction}"}]
        },
        "contents": [{
            "role": "user",
            "parts": [{
                "text": f"Mission: {task}\nContext: {context}"
            }]
        }],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 2048
        }
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            url,
            params={"key": GEMINI_KEY},
            json=payload
        )
        response.raise_for_status()
        data = response.json()

        return data["candidates"][0]["content"]["parts"][0]["text"]


async def ask_groq(role, instruction, task, context=""):
    if not GROQ_KEY:
        raise Exception("Groq key missing")

    headers = {
        "Authorization": f"Bearer {GROQ_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": f"You are SKY AI {role}. {instruction}"
            },
            {
                "role": "user",
                "content": f"Mission: {task}\nContext: {context}"
            }
        ],
        "temperature": 0.4,
        "max_tokens": 2048
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


async def ask_agent(role, instruction, task, context=""):
    errors = []

    if GEMINI_KEY:
        try:
            result = await ask_gemini(
                role, instruction, task, context
            )
            return {"provider": "Gemini", "text": result}
        except Exception as error:
            errors.append(f"Gemini: {type(error).__name__}")

    if GROQ_KEY:
        try:
            result = await ask_groq(
                role, instruction, task, context
            )
            return {"provider": "Groq", "text": result}
        except Exception as error:
            errors.append(f"Groq: {type(error).__name__}")

    raise HTTPException(
        status_code=503,
        detail="All AI providers failed: " + ", ".join(errors)
    )


@app.get("/")
async def home():
    return {"message": "SKY AI AGENT is running"}


@app.get("/api/health")
async def health():
    return {
        "ok": True,
        "key_configured": bool(GEMINI_KEY or GROQ_KEY),
        "providers": {
            "gemini": bool(GEMINI_KEY),
            "groq": bool(GROQ_KEY)
        }
    }


@app.post("/api/mission")
async def run_mission(mission: Mission):
    task = mission.task.strip()

    if len(task) < 3:
        raise HTTPException(400, "Please enter a mission")

    try:
        commander = await ask_agent(
            "COMMANDER",
            "Create a plan and coordinate the other agents.",
            task
        )

        researcher, developer = await asyncio.gather(
            ask_agent(
                "RESEARCHER",
                "Research the task and identify assumptions.",
                task,
                commander["text"]
            ),
            ask_agent(
                "DEVELOPER",
                "Create technical solutions and code if needed.",
                task,
                commander["text"]
            )
        )

        auditor = await ask_agent(
            "AUDITOR",
            "Review all work, identify errors and suggest improvements.",
            task,
            (
                f"Plan: {commander['text']}\n"
                f"Research: {researcher['text']}\n"
                f"Development: {developer['text']}"
            )
        )

        return {
            "commander": commander,
            "researcher": researcher,
            "developer": developer,
            "auditor": auditor,
            "status": "Mission completed"
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            502,
            "Mission failed. Check server logs."
        )
