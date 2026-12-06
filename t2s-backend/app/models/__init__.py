"""Import model modules so all mapped tables register on ``Base.metadata``.

Model modules should import ``Base`` from ``app.db.base`` and refer to related
models by string name in relationships. The base module deliberately does not
import this package, which keeps metadata ownership one-way and avoids cycles.
"""

from app.models.auth_token import AuthToken
from app.models.user import User
from app.models.profile import AlumniProfile, StudentProfile, TeacherProfile
from app.models.room import MembershipRequest, RoomMembership, TechnicalRoom
from app.models.skill import Interest, Skill, UserInterest, UserSkill
from app.models.task import Task
from app.models.submission import Submission
from app.models.evaluation import Evaluation
from app.models.hackathon import Hackathon, HackathonEligibleRole, HackathonRegistration, HackathonRegistrationMember
from app.models.hackathon_submission import HackathonSubmission
from app.models.project import Project
from app.models.team import Team, TeamMembership, TeamInvitation, TeamJoinRequest
from app.models.opportunity import Opportunity, OpportunityApplication
from app.models.notification import Notification
from app.models.student_reminder import StudentReminder
from app.models.resource import Resource
from app.models.ai_conversation import AIConversation, AIConversationMessage
from app.models.ai_conversation import AIConversation, AIConversationMessage
from app.models.alumni import CareerGuidance, MentorshipRequest
from app.models.student_record import StudentPortfolioRecord

from app.models import (
    ai,
    audit_log,
    auth_token,
    evaluation,
    hackathon,
    notification,
    student_reminder,
    ai_conversation,
    ai_conversation,
    opportunity,
    profile,
    progress,
    project,
    research,
    resource,
    room,
    skill,
    submission,
    task,
    team,
    user,
)

__all__ = [
    "AuthToken",
    "User",
    "AlumniProfile",
    "StudentProfile",
    "TeacherProfile",
    "CareerGuidance",
    "MentorshipRequest",
    "StudentPortfolioRecord",
    "Interest",
    "Resource",
    "Skill",
    "UserInterest",
    "UserSkill",
    "MembershipRequest",
    "RoomMembership",
    "TechnicalRoom",
    "Task",
    "Submission",
    "HackathonSubmission",
    "Opportunity",
    "OpportunityApplication",
    "Notification",
    "StudentReminder",
    "AIConversation",
    "AIConversationMessage",
    "AIConversation",
    "AIConversationMessage",
    "Evaluation",
    "ai",
    "audit_log",
    "auth_token",
    "evaluation",
    "hackathon",
    "notification",
    "student_reminder",
    "ai_conversation",
    "ai_conversation",
    "opportunity",
    "profile",
    "progress",
    "project",
    "research",
    "resource",
    "room",
    "skill",
    "submission",
    "task",
    "team",
    "user",
]
