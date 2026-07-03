from ..utils.helpers import is_chinese

DEFAULT_TRANSLATE_PROMPT = (
    "You are a translator. Translate the following Chinese text to English. "
    "Keep it concise and natural. Only return the translation, no explanations."
)


async def translate_to_english(
    text: str, llm_manager, custom_prompt: str | None = None
) -> str:
    if not is_chinese(text):
        return text
    system = custom_prompt or DEFAULT_TRANSLATE_PROMPT
    return await llm_manager.chat(system, text)
