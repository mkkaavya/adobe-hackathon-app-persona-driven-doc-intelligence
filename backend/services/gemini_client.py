import os
import google.genai as genai

_client = None

def gm_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    return _client

def explain_relevance(query: str, result: dict) -> str:
    """
    Ask Gemini 2.5 Flash to briefly explain why the result is relevant.
    """
    client = gm_client()
    prompt = f"""
You are helping a user who highlighted this text in a PDF:

QUERY:
\"\"\"{query}\"\"\"

Candidate section (from {result.get('document')} page {result.get('page_number')}):

Title: {result.get('section_title')}
Snippet: {result.get('snippet')}

In <=2 sentences, explain why this section seems relevant to the query.
"""
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return (resp.text or "").strip()
