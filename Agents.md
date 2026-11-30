# T2S Project Instructions

## Project Overview
T2S is an AI-powered multi-agent intelligent platform.

## Architecture

Frontend:
- Next.js
- React
- TypeScript
- Tailwind CSS

Backend:
- Python
- FastAPI
- SQLAlchemy
- Pydantic
- JWT Authentication

AI:
- LangChain
- Groq API
- ChatGroq

## AI Agents
1. ProfileSkillAgent
2. TaskAgent
3. CareerAgent
4. ResearchAgent
5. TeamMatchingAgent
6. KnowledgeAgent

## Orchestrator Responsibilities
- Intent detection
- Agent routing
- Conversation context management
- Multi-agent coordination
- Error handling
- Response aggregation

## Important Rules

1. Never introduce fake or mock production responses.
2. Never remove existing functionality without permission.
3. Preserve existing frontend UI and design.
4. Use authenticated user data when generating personalized responses.
5. Never fabricate user skills, opportunities or profile information.
6. Maintain backward compatibility with existing APIs.
7. Always investigate the root cause before modifying code.
8. Add regression tests for bug fixes.
9. Do not modify unrelated files.
10. Run relevant tests before reporting completion.

## Development Commands

Backend:
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

Frontend:
npm run dev