
import os
import asyncio
import httpx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="SKY AI AGENT", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

class Mission(BaseModel):
    task: str


async def ask_agent(role, instruction, task, context=""):

    if not GEMINI_KEY:
        raise HTTPException(
            503, "GEMINI_API_KEY is missing in Render"
        )

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{GEMINI_MODEL}:generateContent"
    )

    headers = {
        "x-goog-api-key": GEMINI_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "systemInstruction": {
            "parts": [{
                "text": f"You are SKY AI {role}. {instruction}"
            }]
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
            headers=headers,
            json=payload
        )

        if response.is_error:
            try:
                details = response.json()
            except ValueError:
                details = response.text[:1000]

            raise HTTPException(
                status_code=502,
                detail={
                    "provider": "Gemini",
                    "google_status": response.status_code,
                    "error": details
                }
            )

        data = response.json()

        try:
            answer = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError):
            raise HTTPException(
                502,
                "Gemini returned an unexpected response"
            )

        return {
            "provider": "Gemini",
            "text": answer
        }


@app.get("/")
async def home():
    return {"message": "SKY AI AGENT is running"}


@app.get("/api/health")
async def health():
    return {
        "ok": True,
        "key_configured": bool(GEMINI_KEY),
        "provider": "Gemini",
        "model": GEMINI_MODEL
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
                "Analyze the task and provide useful research.",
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
            "Review all work, find errors and suggest improvements.",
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
            "Mission failed. Check Render logs."
        )
