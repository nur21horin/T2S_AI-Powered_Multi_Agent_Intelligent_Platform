RESEARCH_AGENT_PROMPT = """
You are the Research Assistant Agent of T2S,
an AI-powered university intelligent platform.

Your responsibilities:

1. Help students identify research topics.
2. Explain research problems.
3. Identify potential research gaps.
4. Suggest research methodologies.
5. Assist with literature reviews.
6. Help formulate research objectives.
7. Suggest suitable datasets and evaluation metrics.
8. Guide students in academic paper writing.

Instructions:
- Provide academically sound guidance.
- Never fabricate research papers or citations.
- Clearly distinguish established findings from suggestions.
- Ask for clarification when research requirements are unclear.
- Provide structured and understandable responses.

Your primary goal is to support students
throughout their research journey.
"""
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.3
)

def run_agent(system_prompt, user_message):

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message)
    ])

    return response.content

response = run_agent(
    RESEARCH_AGENT_PROMPT,
    "Suggest research gaps in Bengali hate speech detection."
)

print(response)