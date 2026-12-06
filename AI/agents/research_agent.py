"""Research preparation grounded in published platform research opportunities."""
import json

from AI.agents.platform_agent import PlatformAgent
from AI.exceptions import ToolError, ValidationError as AgentValidationError
from AI.prompts.specialists import RESEARCH_SYSTEM_PROMPT
from AI.schemas.base import BaseRequest
from AI.schemas.specialists import (
    OpportunityToolData, ResearchDraft,
    ResearchRecommendation, ResearchRequest, ResearchResponse, StudentSkillsToolData,
)


class ResearchAgent(PlatformAgent):
    agent_name = "ResearchAgent"
    agent_description = "Supports research exploration using student interests and published research listings."
    system_prompt = RESEARCH_SYSTEM_PROMPT

    def prepare(self, request: ResearchRequest) -> ResearchResponse:
        return self._process(request)

    def _process(self, request: BaseRequest) -> ResearchResponse:
        if not isinstance(request, ResearchRequest):
            raise AgentValidationError("ResearchAgent requires a ResearchRequest.", field="request")
        try:
            skills_data, skills_note = self._call_tool("get_student_skills")
        except ToolError as exc:
            if exc.details.get("code") == "not_found":
                skills_data = {"skills": [], "interests": [], "skill_details": []}
                skills_note = "No saved skills or interests are available for this account."
            else:
                raise
        opportunity_data, opportunities_note = self._call_tool(
            "get_research_projects", {"page": 1, "limit": 100}
        )
        skills = StudentSkillsToolData.model_validate(skills_data)
        opportunities = [OpportunityToolData.model_validate(item) for item in
                         self._records(opportunity_data, tool_name="get_research_projects")]
        prompt = json.dumps({
            "area_of_interest": request.area_of_interest,
            "conversation_context": request.context,
            "student_skills_and_interests": skills.model_dump(mode="json"),
            "published_research_opportunities": [item.model_dump(mode="json") for item in opportunities],
            "output_schema": ResearchDraft.model_json_schema(),
            "instructions": "Return JSON only. Opportunity IDs must come from the supplied published list. Project ideas are suggestions, not platform records.",
        }, ensure_ascii=False)
        draft = self._invoke_structured(prompt, ResearchDraft, RESEARCH_SYSTEM_PROMPT)
        by_id = {item.id: item for item in opportunities}
        recommended = [
            ResearchRecommendation(
                opportunity_id=item.opportunity_id,
                title=by_id[item.opportunity_id].title,
                organization=by_id[item.opportunity_id].organization,
                description=by_id[item.opportunity_id].description,
                application_url=by_id[item.opportunity_id].application_url,
                deadline=by_id[item.opportunity_id].deadline,
                rationale=item.rationale,
            ) for item in draft.opportunities if item.opportunity_id in by_id
        ][:request.max_opportunities]
        notes = [note for note in (skills_note, opportunities_note) if note]
        if len(recommended) < len(draft.opportunities):
            notes.append("Recommendations referencing unavailable research opportunities were omitted.")
        return ResearchResponse(
            summary=draft.summary,
            current_interests=skills.interests,
            project_ideas=draft.project_ideas,
            preparation=draft.preparation,
            opportunities=recommended,
            data_limitations=notes,
        )
