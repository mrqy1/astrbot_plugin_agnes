class LLMManager:
    def __init__(self, context, agnes_provider, config: dict):
        self.context = context
        self.agnes_provider = agnes_provider
        self.config = config

    async def chat(self, system_prompt: str, user_prompt: str) -> str:
        model = self.config.get("llm_model", "")
        if model:
            return await self._use_astrbot_llm(system_prompt, user_prompt, model)
        return await self._use_agnes_chat(system_prompt, user_prompt)

    async def _use_astrbot_llm(
        self, system_prompt: str, user_prompt: str, model: str
    ) -> str:
        llm = self.context.get_llm()
        response = await llm.text_chat(
            prompt=user_prompt,
            system_prompt=system_prompt,
            model=model or None,
        )
        return str(response)

    async def _use_agnes_chat(self, system_prompt: str, user_prompt: str) -> str:
        return await self.agnes_provider.chat(user_prompt, system=system_prompt)
