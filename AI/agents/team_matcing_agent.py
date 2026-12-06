"""Opt-in candidate matching based on complementary platform skills."""
import json

from AI.agents.platform_agent import PlatformAgent
from AI.exceptions import ToolError, ValidationError as AgentValidationError
from AI.prompts.specialists import TEAM_MATCHING_SYSTEM_PROMPT
from AI.schemas.base import BaseRequest
from AI.schemas.specialists import (
    CandidateToolData, ProjectToolData, ResearchTeamRecommendation,
    ResearchTeamToolData, StudentSkillsToolData,
    RequiredSkills, TeamMatchingDraft, TeamMatchingRequest, TeamMatchingResponse,
    TeammateRecommendation,
)


class TeamMatchingAgent(PlatformAgent):
    agent_name = "TeamMatchingAgent"
    agent_description = "Finds opted-in students with complementary skills for a project."
    system_prompt = TEAM_MATCHING_SYSTEM_PROMPT

    def match(self, request: TeamMatchingRequest) -> TeamMatchingResponse:
        return self._process(request)

    def _process(self, request: BaseRequest) -> TeamMatchingResponse:
        if not isinstance(request, TeamMatchingRequest):
            raise AgentValidationError("TeamMatchingAgent requires a TeamMatchingRequest.", field="request")
        if request.research_team_search:
            team_data, team_note = self._call_tool(
                "search_research_teams",
                {
                    "query": request.context.get("query", request.project_context or "")[:160],
                    "page": 1,
                    "limit": 20,
                },
            )
            teams = [
                ResearchTeamToolData.model_validate(item)
                for item in self._records(team_data, tool_name="search_research_teams")
            ]
            return TeamMatchingResponse(
                team_assessment=(
                    f"Found {len(teams)} active public research team(s) in the platform database."
                    if teams
                    else "No matching active public research teams are currently listed in the platform database."
                ),
                required_skills=[],
                candidates=[],
                research_teams=[
                    ResearchTeamRecommendation(
                        team_id=team.id,
                        name=team.name,
                        description=team.description,
                        active_member_count=team.active_member_count,
                        research_project_titles=team.research_project_titles,
                    )
                    for team in teams
                ],
                data_limitations=[team_note] if team_note else [],
            )
        try:
            own_data, own_note = self._call_tool("get_student_skills")
        except ToolError as exc:
            if exc.details.get("code") == "not_found":
                own_data = {"skills": [], "interests": [], "skill_details": []}
                own_note = "No saved skills or interests are available for this account."
            else:
                raise
        own = StudentSkillsToolData.model_validate(own_data)
        required = request.required_skills[:]
        project: ProjectToolData | None = None
        notes = [own_note] if own_note else []
        if request.project_id:
            project_data, project_note = self._call_tool(
                "get_project_requirements", {"project_id": str(request.project_id)}
            )
            project = ProjectToolData.model_validate(project_data)
            if project_note:
                notes.append(project_note)
            if not required:
                required = project.requirements[:20]
        if not required:
            # LLM extracts a bounded query from caller/project context; it cannot search by identity.
            extraction = self._invoke_structured(
                json.dumps({
                    "project_context": request.project_context or "",
                    "conversation_context": request.context,
                    "project_title": project.title if project else None,
                    "project_description": project.description if project else None,
                    "project_objectives": project.objectives if project else None,
                    "student_skills": own.skills,
                    "output_schema": {"required_skills": {"type": "array", "items": {"type": "string", "maxLength": 80}, "maxItems": 20}},
                    "instructions": "Extract concrete skills required to complement the current student's skills. Return JSON only.",
                }), RequiredSkills, TEAM_MATCHING_SYSTEM_PROMPT
            )
            required = extraction.required_skills
        required = list(dict.fromkeys(skill.strip() for skill in required if skill.strip()))[:20]
        if not required:
            return TeamMatchingResponse(
                team_assessment="No concrete complementary skills could be identified from the supplied context.",
                required_skills=[], candidates=[], data_limitations=notes,
            )
        candidate_data, candidate_note = self._call_tool(
            "find_complementary_skills", {"skills": required, "page": 1, "limit": 100}
        )
        if candidate_note:
            notes.append(candidate_note)
        candidates = [CandidateToolData.model_validate(item) for item in
                      self._records(candidate_data, tool_name="find_complementary_skills")]
        prompt = json.dumps({
            "project_context": request.project_context or "",
            "conversation_context": request.context,
            "project": project.model_dump(mode="json") if project else None,
            "current_student_skills": own.skills,
            "required_skills": required,
            "opted_in_candidates": [item.model_dump(mode="json") for item in candidates],
            "output_schema": TeamMatchingDraft.model_json_schema(),
            "instructions": "Return JSON only. Candidates must be selected by user_id from opted_in_candidates. Never invent candidate records.",
        }, ensure_ascii=False)
        draft = self._invoke_structured(prompt, TeamMatchingDraft, TEAM_MATCHING_SYSTEM_PROMPT)
        by_id = {item.user_id: item for item in candidates}
        recommendations = [
            TeammateRecommendation(
                user_id=item.user_id,
                department=by_id[item.user_id].department,
                matching_skills=by_id[item.user_id].matching_skills,
                compatibility=item.compatibility,
                rationale=item.rationale,
            ) for item in draft.candidates if item.user_id in by_id
        ][:request.max_candidates]
        if len(recommendations) < len(draft.candidates):
            notes.append("Recommendations referencing unavailable candidates were omitted.")
        return TeamMatchingResponse(
            team_assessment=draft.team_assessment,
            required_skills=required,
            candidates=recommendations,
            data_limitations=notes,
        )
