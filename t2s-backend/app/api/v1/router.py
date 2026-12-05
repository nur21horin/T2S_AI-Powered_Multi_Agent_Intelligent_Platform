from fastapi import APIRouter

from app.api.v1.endpoints import admin, ai_tools, alumni, auth, evaluations, health, leaderboard, profiles, progress, rooms, submissions, tasks, projects, teams, hackathons, hackathon_submissions, opportunities, notifications

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(profiles.router)
api_router.include_router(rooms.router)
api_router.include_router(tasks.router)
api_router.include_router(submissions.router)
api_router.include_router(evaluations.router)
api_router.include_router(progress.router)
api_router.include_router(projects.router)
api_router.include_router(teams.router)
api_router.include_router(hackathons.router)
api_router.include_router(hackathons.registrations_router)
api_router.include_router(hackathon_submissions.router)
api_router.include_router(opportunities.router)
api_router.include_router(alumni.router)
api_router.include_router(leaderboard.router)
api_router.include_router(notifications.router)
api_router.include_router(ai_tools.router)
