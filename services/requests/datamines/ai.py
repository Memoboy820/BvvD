from google import genai
from config import AI_API_KEY, models
import json
import asyncio
from config import prompt
from services.requests.datamines.github import get_compare_data





ai_client = genai.Client(
    api_key=AI_API_KEY
)


def get_ai_response(prompt: str, changed_files: str):
    for model in models:
        try:
            response = ai_client.models.generate_content(
            model=model,
            contents=f'{prompt}\nRaw Datamine Changes:\n{changed_files}',
            config={"response_mime_type": "application/json"}
        )
            ai_text_list = json.loads(response.text)
            return ai_text_list
        except Exception as e:
            print(f'{model} - {str(e)[:100]}')
    return None


async def analyze(self, last_sha, sha):
    compare_data = await get_compare_data(last_sha, sha)
    if compare_data is None:
        return None
    changed_files = compare_data["files"]
    return await asyncio.to_thread(get_ai_response, prompt, changed_files)