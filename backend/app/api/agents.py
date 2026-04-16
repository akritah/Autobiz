from fastapi import APIRouter, Depends, HTTPException
from ..services.agent_service import AgentService
from pydantic import BaseModel

router = APIRouter()
agent_service = AgentService()

class QueryRequest(BaseModel):
    query: str

class BusinessDataRequest(BaseModel):
    data: str

@router.post("/chat")
async def chat_with_agents(request: QueryRequest):
    try:
        result = await agent_service.get_action_recommendation(request.query)
        return {"response": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze")
async def analyze_business(request: BusinessDataRequest):
    try:
        result = await agent_service.run_business_analysis(request.data)
        return {"analysis": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
