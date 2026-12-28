from google import genai
from config import AI_API_KEY, models, prompt, EVENTS_PROMPT
from services.utils import from_unix, to_unix, is_valid
import json
import asyncio
import logging
from services.requests.datamines.github import get_compare_data

logger = logging.getLogger(__name__)



ai_client = genai.Client(
    api_key=AI_API_KEY
)

# ============= датамины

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


async def analyze(last_sha, sha):
    compare_data = await get_compare_data(last_sha, sha)
    if compare_data is None:
        return None
    changed_files = compare_data["files"]
    return await asyncio.to_thread(get_ai_response, prompt, changed_files)




# ==================== ивенты

async def analyze_for_events(text, news_date, known):
    known_text = "\n".join(
        f"- {row[2]}, ends {from_unix(row[4]):%Y-%m-%d %H:%M}" for row in known
    )

    for model in models:
        try:
            response = await ai_client.aio.models.generate_content(
                model=model,
                contents=(
                    f"Publication date: {from_unix(news_date):%Y-%m-%d}\n"
                    f"Known events:\n{known_text}\n\n"
                    f"News:\n{text}"
                ),
                config={
                    "system_instruction": EVENTS_PROMPT,
                    "response_mime_type": "application/json",
                },
            )
            items = json.loads(response.text)
            break
        except Exception as e:
            logger.warning("%s - %s", model, str(e)[:100])
    else:
        raise RuntimeError("Ни одна модель не ответила")



    events = []
    for event in items:
        try:
            event["starts_at"] = to_unix(event["starts_at"]) if event["starts_at"] else None
            event["ends_at"] = to_unix(event["ends_at"])

            if is_valid(event, text, news_date):
                events.append(event)
            else:
                logger.warning("Событие не прошло проверку: %s", event)
        except (KeyError, TypeError, ValueError):
            logger.warning("ИИ вернул неверный формат: %s", event)

    logger.info(f"найдено событий: {len(events)}")

    return events