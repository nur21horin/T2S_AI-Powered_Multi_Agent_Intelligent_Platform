"""Authenticated chat endpoint for the existing T2S AI Orchestrator."""
import logging
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from sqlalchemy import select

from AI.agents.orchestrator import Orchestrator
from AI.exceptions import AIError, ConfigurationError
from AI.schemas.orchestrator import OrchestratorRequest
from AI.tools.platform import PlatformToolExecutor
from app.api.deps import get_ai_tools_service
from app.core.exceptions import ServiceUnavailableError
from app.core.exceptions import NotFoundError
from app.models.ai_conversation import AIConversation, AIConversationMessage
from app.schemas.ai_chat import AIChatRequest, AIChatResponse, AIConversationHistory, ChatMessage, AIAgentResult
from app.services.ai_tools_service import AIToolsService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/conversations/{conversation_id}", response_model=AIConversationHistory)
def get_conversation(
    conversation_id: UUID,
    tool_service: Annotated[AIToolsService, Depends(get_ai_tools_service)],
) -> AIConversationHistory:
    """Return only the authenticated user's own recent conversation turns."""
    conversation = tool_service.db.scalar(select(AIConversation).where(
        AIConversation.id == conversation_id,
        AIConversation.user_id == tool_service.actor.id,
    ))
    if conversation is None:
        raise NotFoundError("Conversation not found.")
    messages = list(tool_service.db.scalars(
        select(AIConversationMessage)
        .where(AIConversationMessage.conversation_id == conversation.id)
        .order_by(AIConversationMessage.created_at.desc(), AIConversationMessage.id.desc())
        .limit(40)
    ))
    return AIConversationHistory(
        conversation_id=conversation.id,
        messages=[ChatMessage(role=item.role, content=item.content) for item in reversed(messages)],
    )


@router.post("/chat", response_model=AIChatResponse, summary="Chat with T2S AI specialists")
def chat(
    data: AIChatRequest,
    tool_service: Annotated[AIToolsService, Depends(get_ai_tools_service)],
) -> AIChatResponse:
    """Run the orchestrator with platform tools bound to the authenticated user."""
    try:
        db = tool_service.db
        actor = tool_service.actor
        if data.conversation_id is not None:
            conversation = db.scalar(select(AIConversation).where(
                AIConversation.id == data.conversation_id,
                AIConversation.user_id == actor.id,
            ))
            if conversation is None:
                raise NotFoundError("Conversation not found.")
            prior_messages = list(db.scalars(
                select(AIConversationMessage)
                .where(AIConversationMessage.conversation_id == conversation.id)
                .order_by(AIConversationMessage.created_at.desc(), AIConversationMessage.id.desc())
                .limit(19)
            ))
            conversation_id = conversation.id
            history = [
                {"role": item.role, "content": item.content}
                for item in reversed(prior_messages)
            ]
        else:
            conversation = AIConversation(id=uuid4(), user_id=actor.id)
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            conversation_id = conversation.id
            history = [turn.model_dump() for turn in data.conversation_context[-19:]]
            for turn in history:
                db.add(AIConversationMessage(
                    conversation_id=conversation_id, role=turn["role"], content=turn["content"],
                ))
        db.add(AIConversationMessage(
            conversation_id=conversation_id, role="user", content=data.message,
        ))
        db.commit()
        executor = PlatformToolExecutor(tool_service)
        orchestrator = Orchestrator(platform_tools=executor)
        result = orchestrator.run(OrchestratorRequest(
            query=data.message,
            conversation=history,
        ))
        db.add(AIConversationMessage(
            conversation_id=conversation_id, role="assistant", content=result.response,
        ))
        db.commit()
    except ConfigurationError as exc:
        # Keep credentials out of API responses and logs while identifying the
        # exact setting required to initialize the configured Groq provider.
        logger.error("AI chat configuration error: %s", exc.code)
        raise ServiceUnavailableError(
            "AI chat is not configured. Set GROQ_API_KEY in t2s-backend/.env "
            "or the repository-root .env, then restart the backend."
        ) from None
    except NotFoundError:
        raise
    except AIError as exc:
        logger.warning("AI chat could not be initialized: %s", exc.code)
        raise ServiceUnavailableError("AI chat is temporarily unavailable.") from None
    except Exception as exc:
        logger.warning("AI chat request failed: %s", type(exc).__name__)
        raise ServiceUnavailableError("AI chat is temporarily unavailable.") from None

    return AIChatResponse(
        success=result.success,
        answer=result.response,
        selected_agents=result.routed_agents,
        agent_results=[AIAgentResult.model_validate(item.model_dump(mode="json")) for item in result.outcomes],
        request_id=result.request_id,
        conversation_id=conversation_id,
        retry_after_seconds=result.retry_after_seconds,
    )
