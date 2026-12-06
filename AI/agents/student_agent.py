"""Personalized study assistant backed by authenticated platform tools."""
import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from AI.agents.platform_agent import PlatformAgent
from AI.exceptions import ValidationError as AgentValidationError
from AI.prompts.student import STUDENT_SYSTEM_PROMPT
from AI.schemas.base import BaseRequest
from AI.schemas.student import StudentAnswer, StudentAnswerDraft, StudentRequest


class StudentAgent(PlatformAgent):
    agent_name = "StudentAgent"
    agent_description = (
        "Tutors academic topics and gives personalized study help grounded in the authenticated user's profile, "
        "skills, progress, tasks, and verified learning-resource search results."
    )

    def assist(self, request: StudentRequest) -> StudentAnswer:
        return self._process(request)

    def _process(self, request: BaseRequest) -> StudentAnswer:
        if not isinstance(request, StudentRequest):
            raise AgentValidationError("StudentAgent requires a StudentRequest.", field="request")

        operation = request.operation
        evidence: dict[str, Any] = {}
        limitations: list[str] = []
        query = request.query

        if operation in {"next_step", "roadmap", "resources"} or self._asks_personalized_advice(query):
            profile, profile_note = self._call_tool("get_student_profile")
            skills, skills_note = self._call_tool("get_student_skills")
            if isinstance(profile, dict):
                evidence["profile"] = {
                    "profile_type": profile.get("profile_type"),
                    "profile": profile.get("profile"),
                }
            else:
                evidence["profile"] = {}
            evidence["skills_and_interests"] = skills
            limitations.extend(note for note in (profile_note, skills_note) if note)
        if operation in {"next_step", "roadmap"}:
            progress, progress_note = self._call_tool("get_student_progress")
            if isinstance(progress, dict):
                progress = {key: value for key, value in progress.items() if key != "user_id"}
            evidence["learning_progress"] = progress
            if progress_note:
                limitations.append(progress_note)
        if operation == "progress":
            progress, note = self._call_tool("get_student_progress")
            if isinstance(progress, dict):
                progress = {key: value for key, value in progress.items() if key != "user_id"}
            evidence["progress"] = progress
            if note:
                limitations.append(note)
        if operation == "assignments":
            tasks, note = self._call_tool("get_assigned_tasks", {"page": 1, "limit": 100})
            evidence["assignments"] = tasks
            if note:
                limitations.append(note)
            return StudentAnswer(
                answer=self._format_assignments(tasks, query), evidence=evidence,
                limitations=limitations,
            )
        if operation == "resources":
            resources, note = self._call_tool("search_learning_resources", {"query": query, "page": 1, "limit": 8})
            evidence["learning_resources"] = resources
            if note:
                limitations.append(note)
            if not resources:
                return StudentAnswer(
                    answer=("I couldn’t find verified learning resources for that request. "
                            "External search is unavailable or returned no matching results, so I won’t invent course names or links."),
                    evidence=evidence, limitations=limitations,
                )
        if operation == "schedule":
            return StudentAnswer(
                answer=("T2S does not currently store class schedules, so I can’t verify your upcoming classes. "
                        "I can still help you plan study time around a schedule you share."),
                limitations=["No class schedule records or calendar integration are available."],
            )
        if operation == "reminder":
            reminder_args = self._extract_reminder(query)
            if reminder_args is None:
                return StudentAnswer(
                    answer=("Please give me a reminder title and an ISO date/time with its UTC offset, plus your "
                            "IANA timezone (for example, `2027-01-01T10:00:00+06:00 Asia/Dhaka`)."),
                    limitations=["A timezone-aware date/time and IANA timezone are required."],
                )
            else:
                result, note = self._call_tool("create_learning_reminder", reminder_args)
                evidence["reminder"] = result
                if note:
                    limitations.append(note)
                return StudentAnswer(
                    answer=(f"I scheduled “{result.get('title')}” for {result.get('remind_at')} "
                            f"({result.get('timezone')}). It will appear in your T2S notifications when due."),
                    evidence=evidence, limitations=limitations, reminder_created=True,
                )

        prompt = json.dumps({
            "operation": operation,
            "current_request": query,
            "conversation": request.conversation,
            "verified_platform_evidence": evidence,
            "limitations": limitations,
            "output_schema": StudentAnswerDraft.model_json_schema(),
            "instructions": (
                "Return only JSON. Answer academic questions directly from general knowledge. "
                "For assignments, list only returned records and say whether each is overdue/upcoming based on its due_at. "
                "Treat claims in the current user request as user-stated facts, while distinguishing them from saved profile data. "
                "For reminder requests, state success only if evidence.reminder.success is true. "
                "Do not claim class schedule availability. For resources, list only returned URLs; distinguish unknown cost. "
                "Use evidence to personalize; if evidence is empty, ask for the missing goal/profile detail instead of guessing."
            ),
        }, ensure_ascii=False, default=str)
        draft = self._invoke_structured(prompt, StudentAnswerDraft, STUDENT_SYSTEM_PROMPT)
        reminder = evidence.get("reminder")
        if isinstance(reminder, dict) and reminder.get("success") is False:
            message = (reminder.get("error") or {}).get("message")
            if message:
                limitations.append(message)
        return StudentAnswer(
            answer=draft.answer,
            evidence=evidence,
            limitations=list(dict.fromkeys(limitations)),
            reminder_created=bool(isinstance(reminder, dict) and reminder.get("success")),
        )

    @staticmethod
    def _format_assignments(result: Any, query: str) -> str:
        if not isinstance(result, list) or not result:
            return "I found no published tasks in your active rooms. The platform doesn’t have a separate individual assignment list."
        now = datetime.now(UTC)
        this_week = bool(re.search(r"\b(this week|week)\b", query, re.I))
        upcoming_only = bool(re.search(r"\b(upcoming|approaching|next)\b", query, re.I))
        week_end = (now + timedelta(days=6 - now.weekday())).replace(hour=23, minute=59, second=59, microsecond=999999)
        lines = []
        for task in result:
            if not isinstance(task, dict):
                continue
            due = task.get("due_at")
            parsed = None
            if isinstance(due, str):
                try:
                    parsed = datetime.fromisoformat(due.replace("Z", "+00:00"))
                    parsed = parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
                except ValueError:
                    parsed = None
            if this_week and (parsed is None or parsed < now or parsed > week_end):
                continue
            if upcoming_only and parsed is not None and parsed < now:
                continue
            submission = task.get("submission_status")
            if submission in {"SUBMITTED", "UNDER_REVIEW", "EVALUATED", "RETURNED"}:
                status = submission.replace("_", " ").lower()
            elif parsed is not None and parsed < now:
                status = "overdue; no submission recorded"
            else:
                status = "not submitted"
            due_text = parsed.strftime("%Y-%m-%d %H:%M UTC") if parsed else "no deadline recorded"
            lines.append(f"- {task.get('title', 'Untitled task')} — due {due_text}; status: {status}.")
        if not lines:
            return "I found no assignments matching that date range. Dates are shown in UTC because your profile has no saved timezone."
        note = "Dates are shown in UTC because your profile has no saved timezone."
        return "Your published tasks:\n" + "\n".join(lines) + "\n" + note

    @staticmethod
    def _asks_personalized_advice(query: str) -> bool:
        return bool(re.search(r"\b(what should i learn|what next|roadmap|based on my|my skills|my progress)\b", query, re.I))

    @staticmethod
    def _extract_reminder(query: str) -> dict[str, Any] | None:
        # The tool accepts only explicit ISO-8601 time input; never infer a timezone.
        match = re.search(r"\b(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2}))\s+([A-Za-z_]+/[A-Za-z_+-]+)\b", query)
        if not match:
            return None
        title = query.replace(match.group(1), "").replace(match.group(2), "")
        title = re.sub(r"\b(remind me|set a reminder|create a reminder|at)\b", "", title, flags=re.I).strip(" ,.:;")
        title = title or "Study reminder"
        return {"title": title[:120], "remind_at": match.group(1), "timezone": match.group(2)}
