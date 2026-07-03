import asyncio

from astrbot.core.message.components import Image, Video

from ..providers.base import GenerateResult
from ..providers.agnes import AgnesProvider
from ..core.llm import LLMManager
from .translate import translate_to_english
from .prompt_optimizer import optimize


async def translate_and_optimize(
    prompt: str, config: dict, llm_manager: LLMManager
) -> str:
    if config.get("auto_translate", False):
        prompt = await translate_to_english(
            prompt, llm_manager, config.get("translate_prompt")
        )
    if config.get("auto_optimize", False):
        level = config.get("optimize_level", "standard")
        custom_prompts = {
            "light": config.get("optimize_prompt_light"),
            "standard": config.get("optimize_prompt_standard"),
            "detailed": config.get("optimize_prompt_detailed"),
        }
        custom_prompts = {k: v for k, v in custom_prompts.items() if v}
        prompt = await optimize(prompt, llm_manager, level, custom_prompts)
    return prompt


async def handle_image_generation_return(
    prompt: str,
    config: dict,
    llm_manager: LLMManager,
    agnes_provider: AgnesProvider,
) -> GenerateResult:
    prompt = await translate_and_optimize(prompt, config, llm_manager)
    return await agnes_provider.generate_image(
        prompt=prompt,
        model=config.get("image_model", "agnes-image-2.1-flash"),
        size=config.get("image_size", "1024x1024"),
    )


async def handle_image_generation_yield(
    prompt: str,
    config: dict,
    llm_manager: LLMManager,
    agnes_provider: AgnesProvider,
    event,
):
    yield event.plain_result("🎨 正在画，请稍候...")
    prompt = await translate_and_optimize(prompt, config, llm_manager)
    result = await agnes_provider.generate_image(
        prompt=prompt,
        model=config.get("image_model", "agnes-image-2.1-flash"),
        size=config.get("image_size", "1024x1024"),
    )
    if result.success:
        image = Image.fromBytes(result.data)
        yield event.chain_result([image])
    else:
        yield event.plain_result(f"图片生成失败: {result.error}")


def _video_config(config: dict) -> dict:
    duration = int(config.get("video_duration", "5"))
    return {
        "model": config.get("video_model", "agnes-video-v2.0"),
        "duration_sec": duration,
        "max_wait": config.get("max_poll_wait", 180),
    }


async def handle_video_generation_return(
    prompt: str,
    config: dict,
    llm_manager: LLMManager,
    agnes_provider: AgnesProvider,
) -> GenerateResult:
    prompt = await translate_and_optimize(prompt, config, llm_manager)
    return await agnes_provider.generate_video(
        prompt=prompt,
        **_video_config(config),
    )


async def handle_video_generation_yield(
    prompt: str,
    config: dict,
    llm_manager: LLMManager,
    agnes_provider: AgnesProvider,
    event,
):
    prompt = await translate_and_optimize(prompt, config, llm_manager)
    duration = int(config.get("video_duration", "5"))
    yield event.plain_result(f"⏳ 正在生成{duration}秒视频，请稍候...")
    asyncio.create_task(_poll_video_and_send(prompt, config, agnes_provider, event))


async def _poll_video_and_send(
    prompt: str,
    config: dict,
    agnes_provider: AgnesProvider,
    event,
):
    try:
        result = await agnes_provider.generate_video(
            prompt=prompt,
            **_video_config(config),
        )
        if result.success:
            try:
                await event.send(event.chain_result([Video.fromURL(result.data)]))
            except Exception:
                await event.send(event.plain_result(f"✅ 视频生成完成\n{result.data}"))
        else:
            await event.send(event.plain_result(f"❌ 视频生成失败: {result.error}"))
    except Exception as e:
        await event.send(event.plain_result(f"❌ 视频生成异常: {e}"))
