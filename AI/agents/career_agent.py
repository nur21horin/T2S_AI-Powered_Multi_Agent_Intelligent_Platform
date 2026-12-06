"""Career guidance grounded in the caller's skills and published opportunities."""
import json

from AI.agents.platform_agent import PlatformAgent
from AI.exceptions import ToolError, ValidationError as AgentValidationError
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
        try:
            skills_data, skills_note = self._call_tool("get_student_skills")
        except ToolError as exc:
            if exc.details.get("code") == "not_found":
                skills_data = {"skills": [], "interests": [], "skill_details": []}
                skills_note = "No saved skills or interests are available for this account."
            else:
                raise
        profile = None
        profile_note = None
        try:
            profile_data, profile_note = self._call_tool("get_student_profile")
            if isinstance(profile_data, dict):
                # Never expose account identifiers to the model; only use the profile facts.
                profile = {
                    "profile_type": profile_data.get("profile_type"),
                    "profile": profile_data.get("profile") if isinstance(profile_data.get("profile"), dict) else None,
                }
        except ToolError as exc:
            if exc.details.get("code") != "not_found":
                raise
            profile_note = "No saved profile is available for this account."
        opportunity_data, opportunities_note = self._call_tool(
            "get_available_opportunities", {"page": 1, "limit": 100}
        )
        skills = StudentSkillsToolData.model_validate(skills_data)
        opportunities = [OpportunityToolData.model_validate(item) for item in
                         self._records(opportunity_data, tool_name="get_available_opportunities")]
        prompt = json.dumps({
            "career_goal": request.career_goal,
            "student_profile": profile,
            "student_skills_and_interests": skills.model_dump(mode="json"),
            "latest_user_message": request.context.get("query", request.career_goal),
            "conversation_context": request.context.get("conversation", ""),
            "published_opportunities": [item.model_dump(mode="json") for item in opportunities],
            "output_schema": CareerDraft.model_json_schema(),
            "instructions": (
                "Return JSON only. Ground statements about existing profile, skills, and interests only in the "
                "supplied profile and skills data; distinguish user-stated information in the latest message "
                "from saved profile facts. Treat the latest user message as the specific request, account for "
                "skills they say they already know, and do not repeat prior roadmap items unless asked. Skill gaps "
                "and roadmap items are suggestions, not facts about the user. Select opportunity IDs only from "
                "published_opportunities. Never invent relevance scores or verified matches; relevance must be "
                "null when the platform has no structured matching data. If the latest request asks for a job "
                "description, internship announcement, CV text, or portfolio copy, put the requested draft in "
                "draft_content. Treat it as unapproved draft text, not a real or published opening. Use bracketed "
                "placeholders for missing employer, pay, dates, eligibility, or application details; do not invent "
                "those facts. For CV or interview preparation, use only facts supplied by the user or saved profile "
                "and clearly mark suggested wording."
            ),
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
                relevance=None,
                rationale=(
                    "Published opportunity lists matching skills: "
                    + ", ".join(by_id[item.opportunity_id].matching_skills)
                    if by_id[item.opportunity_id].matching_skills
                    else "Published opportunity; the platform provides no structured skill-match data."
                ),
            ) for item in draft.opportunities if item.opportunity_id in by_id
        ][:request.max_opportunities]
        notes = [note for note in (profile_note, skills_note, opportunities_note) if note]
        if not skills.skills and not skills.interests:
            notes.append(
                "No saved skills or interests are available; guidance is not personalized to saved skill data."
            )
        # Keep profile facts in the summary deterministic. The LLM's narrative and
        # roadmap are advice, while current profile claims come only from tool data.
        summary_parts = []
        if skills.skills:
            summary_parts.append("Your saved skills include " + ", ".join(skills.skills) + ".")
        if skills.interests:
            summary_parts.append("Your saved interests include " + ", ".join(skills.interests) + ".")
        if not summary_parts:
            summary_parts.append("I do not have saved skills or interests to verify against.")
        summary_parts.append("The roadmap below is tailored to your latest message and is advisory.")
        if not opportunities:
            notes.append("No published career opportunities are currently available.")
        if len(recommended) < len(draft.opportunities):
            notes.append("Recommendations referencing unavailable opportunities were omitted.")
        return CareerResponse(
            summary=" ".join(summary_parts),
            current_skills=skills.skills,
            skill_gaps=draft.skill_gaps,
            roadmap=draft.roadmap,
            opportunities=recommended,
            data_limitations=notes,
            draft_content=draft.draft_content,
        )
