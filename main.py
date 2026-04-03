"""
CUPS v3.1 — AI Coffee Sommelier OS
FastAPI backend — Multi-Agent Orchestrator (upgraded)
"""

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import sys, os

sys.path.insert(0, os.path.dirname(__file__))

from agents import (
    preference_agent,
    memory_agent,
    recommendation_agent,
    bean_agent,
    exploration_agent,
    feedback_agent,
    formatter_agent,
)

app = FastAPI(title="CUPS v3.1 — AI Coffee Sommelier OS", version="3.1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")


class ChatRequest(BaseModel):
    message: str
    user_id: str = "guest"

class FeedbackRequest(BaseModel):
    user_id: str = "guest"
    coffee_id: str
    feedback: str


@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())


@app.post("/chat")
async def chat(req: ChatRequest):
    """
    7-Agent pipeline (v3.1):
    1. Preference Agent   → NLP → taste vector
    2. Memory Agent       → EMA profile blend
    3. Recommendation     → cosine similarity ranking
    4. Bean Intelligence  → enrich primary with bean data
    5. Exploration Agent  → always-on secondary recommendation
    6. Bean Intelligence  → enrich secondary too
    7. Formatter          → dual-card + explanation + taste bars
    """
    try:
        query = req.message.strip()
        if not query:
            return JSONResponse({"error": "Empty query"}, status_code=400)

        user_id = req.user_id

        # 1. Extract taste signals
        query_vector = preference_agent.run(query)

        # 2. Build blended profile
        blended_vector = memory_agent.update(user_id, query_vector)
        profile_vector = memory_agent.get_profile(user_id)["vector"]
        top_prefs = memory_agent.get_top_preferences(user_id)

        # 3. Primary recommendation
        primary = recommendation_agent.run(blended_vector)
        alternatives = recommendation_agent.get_alternatives(blended_vector, primary["id"], n=2)

        # 4. Bean intelligence for primary
        primary_bean = bean_agent.run(primary)

        # 5. Exploration — always returns a secondary
        secondary = exploration_agent.run(
            user_id=user_id,
            primary_id=primary["id"],
            primary_category=primary["category"],
            primary_vector=primary["taste_vector"],
        )

        # 6. Bean intelligence for secondary
        secondary_bean = bean_agent.run(secondary) if secondary else None

        # 7. Format full response
        response = formatter_agent.run(
            coffee=primary,
            bean_intelligence=primary_bean,
            alternatives=alternatives,
            discovery=secondary,
            profile_vector=profile_vector,
            query_vector=query_vector,
            top_prefs=top_prefs,
            exploration_bean=secondary_bean,
        )

        return JSONResponse(response)

    except Exception as e:
        # Graceful fallback — UI never gets a blank
        from data.coffee_db import COFFEE_DB
        cappuccino = next((c for c in COFFEE_DB if c["id"] == "cappuccino"), COFFEE_DB[3])
        fallback_bean = bean_agent.run(cappuccino)
        return JSONResponse({
            "primary": {
                "id": "cappuccino", "name": "Cappuccino", "category": "Espresso-Based",
                "emoji": "☕", "description": cappuccino["description"],
                "flavor_notes": cappuccino["flavor_notes"], "brew_time": cappuccino["brew_time"],
                "taste_vector": cappuccino["taste_vector"], "bean": fallback_bean,
                "match": "Default", "match_pct": 50,
                "tags": cappuccino["flavor_notes"][:4],
                "why_this_recommendation": "A timeless classic — balanced body, creamy texture, and comforting depth. Always a safe harbour.",
            },
            "exploration": None,
            "taste_profile": {"bars": [], "radar": None},
            "alternatives": [], "top_preferences": [],
            "coffee": {"name": "Cappuccino", "emoji": "☕"},
            "match": "Default", "match_pct": 50,
            "tags": ["balanced", "creamy", "classic"],
            "bean_intelligence": fallback_bean,
            "taste_radar": None,
            "explanation": "A timeless classic — always a safe harbour.",
            "discovery": None,
        }, status_code=200)


@app.post("/feedback")
async def give_feedback(req: FeedbackRequest):
    result = feedback_agent.process(req.user_id, req.coffee_id, req.feedback)
    return JSONResponse(result)


@app.get("/state")
async def debug_state(user_id: str = "guest"):
    profile = memory_agent.get_profile(user_id)
    return JSONResponse({
        "user_id": user_id,
        "profile": profile,
        "top_preferences": memory_agent.get_top_preferences(user_id),
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
