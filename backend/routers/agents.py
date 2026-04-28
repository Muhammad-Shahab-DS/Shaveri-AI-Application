from fastapi import APIRouter, HTTPException, Depends
from backend.models.agent import (
    CreateAgentRequest, UpdateAgentRequest, AgentStatusRequest, TestAgentRequest,
)
from backend.services.agent_service import AgentService
from backend.services.ai_service import ai_client
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response

router = APIRouter(prefix="/api/agents", tags=["Agents"])


@router.get("")
async def list_agents(current_user: dict = Depends(get_current_tenant)):
    agents = await AgentService.get_agents(current_user["sub"])
    return success_response(data=agents)


@router.post("")
async def create_agent(data: CreateAgentRequest,
                       current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.create_agent(
        current_user["sub"],
        data.model_dump(),
    )
    return success_response(data=agent, message="Agent created successfully")


@router.get("/{agent_id}")
async def get_agent(agent_id: str, current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return success_response(data=agent)


@router.put("/{agent_id}")
async def update_agent(agent_id: str, data: UpdateAgentRequest,
                       current_user: dict = Depends(get_current_tenant)):
    update_data = {}
    dump = data.model_dump(exclude_none=True)
    for key, value in dump.items():
        if isinstance(value, dict):
            for k, v in value.items():
                update_data[f"{key}.{k}"] = v
        else:
            update_data[key] = value

    agent = await AgentService.update_agent(agent_id, current_user["sub"], update_data)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return success_response(data=agent, message="Agent updated successfully")


@router.delete("/{agent_id}")
async def delete_agent(agent_id: str, current_user: dict = Depends(get_current_tenant)):
    deleted = await AgentService.delete_agent(agent_id, current_user["sub"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Agent not found")
    return success_response(message="Agent deleted successfully")


@router.patch("/{agent_id}/status")
async def update_status(agent_id: str, data: AgentStatusRequest,
                        current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.update_agent_status(agent_id, current_user["sub"], data.status)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return success_response(data=agent, message=f"Agent {data.status}")


@router.post("/{agent_id}/test")
async def test_agent(agent_id: str, data: TestAgentRequest,
                     current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    try:
        result = await ai_client.chat(
            agent_id=agent_id,
            tenant_id=current_user["sub"],
            message=data.message,
            conversation_history=data.conversation_history or [],
            channel="test",
        )
        return success_response(data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")


@router.post("/{agent_id}/duplicate")
async def duplicate_agent(agent_id: str, current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Build new agent data from existing
    new_data = {
        "name": agent["name"] + " (Copy)",
        "description": agent.get("description"),
        "business_type": agent.get("business_type"),
        "icon": agent.get("icon", "bot"),
        "language_mode": agent.get("language_mode", "auto"),
        "persona": agent.get("persona", {}),
        "ai_config": agent.get("ai_config", {}),
    }

    new_agent = await AgentService.create_agent(current_user["sub"], new_data)
    return success_response(data=new_agent, message="Agent duplicated successfully")


@router.get("/{agent_id}/stats")
async def get_agent_stats(agent_id: str, current_user: dict = Depends(get_current_tenant)):
    stats = await AgentService.get_agent_stats(agent_id, current_user["sub"])
    return success_response(data=stats)
