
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
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")

class Mission(BaseModel):
    task: str

async def ask_agent(role, instruction, task, context=""):
    if not API_KEY:
        raise HTTPException(503, "API key is not configured")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": f"You are SKY AI {role}. {instruction}"},
            {"role": "user", "content": f"Mission: {task}\nContext: {context}"}
        ]
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

@app.get("/")
async def home():
    return {"message": "SKY AI AGENT is running"}

@app.get("/api/health")
async def health():
    return {"ok": True, "key_configured": bool(API_KEY)}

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
                "Research the task. Clearly identify assumptions.",
                task,
                commander
            ),
            ask_agent(
                "DEVELOPER",
                "Create the technical solution and code if needed.",
                task,
                commander
            )
        )

        auditor = await ask_agent(
            "AUDITOR",
            "Check all work, find errors and provide improvements.",
            task,
            f"Plan: {commander}\nResearch: {researcher}\nDevelopment: {developer}"
        )

        return {
            "commander": commander,
            "researcher": researcher,
            "developer": developer,
            "auditor": auditor
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(502, str(error))
