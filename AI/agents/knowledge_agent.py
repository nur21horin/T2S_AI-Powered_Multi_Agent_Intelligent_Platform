"""Answers questions from platform resource records without inventing sources."""
import json

from AI.agents.platform_agent import PlatformAgent
from AI.exceptions import ValidationError as AgentValidationError
from AI.prompts.specialists import KNOWLEDGE_SYSTEM_PROMPT
from AI.schemas.base import BaseRequest
from AI.schemas.specialists import (
    KnowledgeDraft, KnowledgeRequest, KnowledgeResponse, KnowledgeSource,
    ResourceToolData,
)


class KnowledgeAgent(PlatformAgent):
    agent_name = "KnowledgeAgent"
    agent_description = "Answers questions using retrievable platform resources."
    system_prompt = KNOWLEDGE_SYSTEM_PROMPT

    def answer(self, request: KnowledgeRequest) -> KnowledgeResponse:
        return self._process(request)

    def _process(self, request: BaseRequest) -> KnowledgeResponse:
        if not isinstance(request, KnowledgeRequest):
            raise AgentValidationError("KnowledgeAgent requires a KnowledgeRequest.", field="request")
        query_args = {"query": request.question, "page": 1, "limit": 100}
        data, note = self._call_tool("semantic_search_resources", query_args)
        if not data:
            data, fallback_note = self._call_tool("retrieve_knowledge_resources", query_args)
            note = fallback_note or note
        resources = [ResourceToolData.model_validate(item) for item in
                     self._records(data, tool_name="knowledge_resource_search")]
        if not resources:
            limitation = note or "No platform knowledge resources were returned."
            return KnowledgeResponse(
                answered=False,
                answer="I can’t provide a platform-grounded answer because no knowledge resources are available.",
                sources=[],
                limitation=limitation,
            )
        prompt = json.dumps({
            "question": request.question,
            "conversation_context": request.context,
            "platform_resources": [resource.model_dump(mode="json") for resource in resources],
            "output_schema": KnowledgeDraft.model_json_schema(),
            "instructions": "Return JSON only. Cite resource_ids only from platform_resources; if evidence is insufficient, say so.",
        }, ensure_ascii=False)
        draft = self._invoke_structured(prompt, KnowledgeDraft, KNOWLEDGE_SYSTEM_PROMPT)
        by_id = {resource.id: resource for resource in resources}
        sources = [
            KnowledgeSource(resource_id=resource_id, title=by_id[resource_id].title, url=by_id[resource_id].url)
            for resource_id in draft.source_ids if resource_id in by_id
        ]
        answer = draft.answer
        limitation = None
        if len(sources) < len(draft.source_ids):
            limitation = "References to unavailable resources were omitted."
        if not sources:
            return KnowledgeResponse(
                answered=False,
                answer="The available resources do not provide a verifiable source for an answer.",
                limitation=limitation or "No usable resource citations were returned.",
            )
        return KnowledgeResponse(answered=True, answer=answer, sources=sources, limitation=limitation)
