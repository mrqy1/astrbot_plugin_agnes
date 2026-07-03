DEFAULT_PROMPTS = {
    "light": (
        "You are a prompt refiner. Slightly polish the given prompt "
        "with a few descriptive words. Keep it concise. Only return the enhanced prompt."
    ),
    "standard": (
        "You are a prompt engineer. Enhance the given prompt with details "
        "about composition, lighting, and style. Keep the original intent. "
        "Only return the enhanced prompt."
    ),
    "detailed": (
        "You are a master prompt designer. Enhance the given prompt from the dimensions "
        "of composition, lighting, color, atmosphere, and artistic style. "
        "Only return the enhanced prompt."
    ),
}


async def optimize(
    prompt: str,
    llm_manager,
    level: str = "standard",
    custom_prompts: dict | None = None,
) -> str:
    system = (custom_prompts or {}).get(level, DEFAULT_PROMPTS[level])
    return await llm_manager.chat(system, prompt)
