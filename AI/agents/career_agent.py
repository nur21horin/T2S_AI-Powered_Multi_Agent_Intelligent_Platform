"""Career guidance grounded in the caller's skills and published opportunities."""
import json

from AI.agents.platform_agent import PlatformAgent
from AI.exceptions import ValidationError as AgentValidationError
from AI.prompts.specialists import CAREER_SYSTEM_PROMPT
from AI.schemas.base import BaseRequest
from AI.schemas.specialists import (
    CareerDraft, CareerRequest, CareerRecommendation, CareerResponse,
    OpportunityToolData, StudentSkillsToolData,
)


class CareerAgent(PlatformAgent):
    agent_name = "CareerAgent"
    agent_description = "Provides career planning grounded in platform skills and published opportunities."
    system_prompt = CAREER_SYSTEM_PROMPT

    def recommend(self, request: CareerRequest) -> CareerResponse:
        return self._process(request)

    def _process(self, request: BaseRequest) -> CareerResponse:
        if not isinstance(request, CareerRequest):
            raise AgentValidationError("CareerAgent requires a CareerRequest.", field="request")
        skills_data, skills_note = self._call_tool("get_student_skills")
        opportunity_data, opportunities_note = self._call_tool(
            "get_available_opportunities", {"page": 1, "limit": 100}
        )
        skills = StudentSkillsToolData.model_validate(skills_data)
        opportunities = [OpportunityToolData.model_validate(item) for item in
                         self._records(opportunity_data, tool_name="get_available_opportunities")]
        prompt = json.dumps({
            "career_goal": request.career_goal,
            "conversation_context": request.context,
            "student_skills": skills.model_dump(mode="json"),
            "published_opportunities": [item.model_dump(mode="json") for item in opportunities],
            "output_schema": CareerDraft.model_json_schema(),
            "instructions": "Return JSON only. Choose opportunity_id values only from published_opportunities.",
        }, ensure_ascii=False)
        draft = self._invoke_structured(prompt, CareerDraft, CAREER_SYSTEM_PROMPT)
        by_id = {item.id: item for item in opportunities}
        recommended = [
            CareerRecommendation(
                opportunity_id=item.opportunity_id,
                title=by_id[item.opportunity_id].title,
                organization=by_id[item.opportunity_id].organization,
                application_url=by_id[item.opportunity_id].application_url,
                deadline=by_id[item.opportunity_id].deadline,
                relevance=item.relevance,
                rationale=item.rationale,
            ) for item in draft.opportunities if item.opportunity_id in by_id
        ][:request.max_opportunities]
        notes = [note for note in (skills_note, opportunities_note) if note]
        if len(recommended) < len(draft.opportunities):
            notes.append("Recommendations referencing unavailable opportunities were omitted.")
        return CareerResponse(
            summary=draft.summary,
            current_skills=skills.skills,
            skill_gaps=draft.skill_gaps,
            roadmap=draft.roadmap,
            opportunities=recommended,
            data_limitations=notes,
        )
