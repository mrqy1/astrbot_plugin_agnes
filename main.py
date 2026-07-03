import asyncio
import random

from astrbot.api.star import Star
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.core.message.components import Image, Video
from astrbot.core.agent.tool import FunctionTool, ToolExecResult
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.astr_agent_context import AstrAgentContext
from mcp.types import CallToolResult, TextContent
from pydantic.dataclasses import dataclass
from pydantic import Field
from typing import Any

from .providers.agnes import AgnesProvider
from .core.llm import LLMManager
from .core.handler import (
    handle_image_generation_return,
    handle_image_generation_yield,
    handle_video_generation_return,
    handle_video_generation_yield,
)
from .core.prompt_optimizer import optimize
from .utils.helpers import extract_prompt


@dataclass
class ImageGenTool(FunctionTool[AstrAgentContext]):
    name: str = "image_gen"
    description: str = (
        "根据文字描述生成图片。调用前确保 prompt 已翻译成英文。"
        "如果用户消息包含 [++proactive++] 标记，表示该话题适合生成图片，应主动调用此工具。"
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "要生成的图片的详细文字描述",
                }
            },
            "required": ["prompt"],
        }
    )

    config: dict = Field(default_factory=dict)
    agnes_provider: Any = None
    llm_manager: Any = None

    async def call(
        self, context: ContextWrapper[AstrAgentContext], **kwargs
    ) -> ToolExecResult:
        event = context.context.event
        await event.send(event.plain_result("🎨 正在画，请稍候..."))
        result = await handle_image_generation_return(
            prompt=kwargs["prompt"],
            config=self.config,
            llm_manager=self.llm_manager,
            agnes_provider=self.agnes_provider,
        )
        if result.success:
            image = Image.fromBytes(result.data)
            await event.send(event.chain_result([image]))
            return "✅ 图片已生成"
        return CallToolResult(
            content=[TextContent(type="text", text=f"图片生成失败: {result.error}")],
            isError=True,
        )


@dataclass
class VideoGenTool(FunctionTool[AstrAgentContext]):
    name: str = "video_gen"
    description: str = "根据文字描述生成视频。当用户想生成视频、制作视频时调用此工具。"
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "要生成的视频的详细文字描述",
                }
            },
            "required": ["prompt"],
        }
    )
    is_background_task: bool = True

    config: dict = Field(default_factory=dict)
    agnes_provider: Any = None
    llm_manager: Any = None

    async def call(
        self, context: ContextWrapper[AstrAgentContext], **kwargs
    ) -> ToolExecResult:
        event = context.context.event
        await event.send(
            event.plain_result("⏳ 视频生成中（约30-90秒），完成后会通知您...")
        )
        asyncio.create_task(self._bg_video_gen(kwargs["prompt"], event))
        return "✅ 视频生成任务已启动"

    async def _bg_video_gen(self, prompt: str, event):
        try:
            result = await handle_video_generation_return(
                prompt=prompt,
                config=self.config,
                llm_manager=self.llm_manager,
                agnes_provider=self.agnes_provider,
            )
            if result.success:
                try:
                    await event.send(event.chain_result([Video.fromURL(result.data)]))
                except Exception:
                    await event.send(
                        event.plain_result(f"✅ 视频生成完成\n{result.data}")
                    )
            else:
                await event.send(event.plain_result(f"❌ 视频生成失败: {result.error}"))
        except Exception as e:
            await event.send(event.plain_result(f"❌ 视频生成异常: {e}"))


class AgnesPluginV2(Star):
    def __init__(self, context, config: dict | None = None):
        super().__init__(config)
        self.context = context
        self.config = config or {}

        api_key = self.config.get("api_key", "")
        self.agnes_provider = AgnesProvider(api_key)
        self.llm_manager = LLMManager(context, self.agnes_provider, self.config)

        image_tool = ImageGenTool()
        image_tool.config = self.config
        image_tool.agnes_provider = self.agnes_provider
        image_tool.llm_manager = self.llm_manager

        video_tool = VideoGenTool()
        video_tool.config = self.config
        video_tool.agnes_provider = self.agnes_provider
        video_tool.llm_manager = self.llm_manager

        self.context.add_llm_tools(image_tool, video_tool)

    @filter.command("draw")
    async def draw(self, event: AstrMessageEvent):
        prompt = extract_prompt(event.message_str, ["/draw"])
        if not prompt:
            yield event.plain_result("用法: /draw <提示词>")
            return
        async for result in handle_image_generation_yield(
            prompt, self.config, self.llm_manager, self.agnes_provider, event
        ):
            yield result

    @filter.command("video")
    async def video(self, event: AstrMessageEvent):
        prompt = extract_prompt(event.message_str, ["/video"])
        if not prompt:
            yield event.plain_result("用法: /video <提示词>")
            return
        async for result in handle_video_generation_yield(
            prompt, self.config, self.llm_manager, self.agnes_provider, event
        ):
            yield result

    @filter.command("optimize")
    async def optimize_prompt(self, event: AstrMessageEvent):
        prompt = extract_prompt(event.message_str, ["/optimize"])
        if not prompt:
            yield event.plain_result("用法: /optimize <提示词>")
            return
        level = self.config.get("optimize_level", "standard")
        custom_prompts = {
            "light": self.config.get("optimize_prompt_light"),
            "standard": self.config.get("optimize_prompt_standard"),
            "detailed": self.config.get("optimize_prompt_detailed"),
        }
        custom_prompts = {k: v for k, v in custom_prompts.items() if v}
        optimized = await optimize(prompt, self.llm_manager, level, custom_prompts)
        yield event.plain_result(f"优化后的提示词:\n{optimized}")

    @filter.event_message_type(filter.EventMessageType.ALL)
    async def on_message(self, event: AstrMessageEvent):
        msg = event.message_str
        if msg.startswith("/"):
            return

        if self.config.get("proactive_enabled", False):
            keywords = self.config.get("proactive_keywords", "")
            if any(kw in msg for kw in keywords.split(",") if kw):
                prob = self.config.get("proactive_probability", 0.3)
                if random.random() < prob:
                    event.message_str = f"[++proactive++] {msg}"
