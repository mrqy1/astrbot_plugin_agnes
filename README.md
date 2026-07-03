# astrbot_plugin_agnes

![Visitors](https://count.getloli.com/@astrbot_plugin_agnes?name=astrbot_plugin_agnes&theme=mincraft&padding=6&offset=0&align=top&scale=1&pixelated=1&darkmode=auto)

基于 Agnes AI API 的多模态生成插件，为 AstrBot提供 Agent 模式下的图片生成、视频生成和提示词优化能力。

## 特性

- **Agent 模式生图/生视频** — Agent 根据对话内容自然调用 `ImageGenTool` / `VideoGenTool`，无需命令
- **手动命令兜底** — `/draw` `/video` `/optimize` 命令直接调用
- **主动分享** — 聊到日常话题（食物、宠物、风景等）时自动触发 Agent 生图
- **中文提示词自动翻译** — 中文→英文翻译后生成，提高质量
- **提示词优化** — 轻量/标准/详细三级优化力度
- **视频生成后台轮询** — 不阻塞 Agent 响应，完成后自动推送

## 安装

将 `astrbot_plugin_agnes` 目录放入 AstrBot 的 `plugins/` 目录，重启 AstrBot。

## 配置

在 AstrBot WebUI 插件配置面板中设置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `api_key` | Agnes AI API Key，从 platform.agnes-ai.com 获取 | (必填) |
| `image_model` | 图片生成模型 | `Agnes Image 2.1 Flash` |
| `video_model` | 视频生成模型 | `Agnes Video V2.0` |
| `video_duration` | 视频时长 | `5秒` |
| `image_size` | 默认图片尺寸 | `1024x1024` |
| `max_poll_wait` | 视频生成轮询超时（秒），手动上限覆盖 | `180` |
| `auto_translate` | 中文提示词自动翻译成英文 | `true` |
| `auto_optimize` | 生成前自动优化提示词 | `false` |
| `optimize_level` | 优化力度 | `标准型` |
| `llm_model` | 翻译/优化使用的模型名（留空用 Agnes 内置） | (留空) |
| `translate_prompt` | 翻译 System Prompt | (内置) |
| `optimize_prompt_light/standard/detailed` | 各级优化 System Prompt | (内置) |
| `proactive_enabled` | 主动分享开关 | `false` |
| `proactive_probability` | 主动分享触发概率 | `0.3` |
| `proactive_keywords` | 主动分享触发关键词 | (内置 20+) |

## 使用方式

### Agent 模式（推荐）

直接在对话中表达意图，Agent 会自动调用工具：

```
你: 画一只在沙滩上散步的猫
🤖 Agent → 调用 ImageGenTool → 推送图片

你: 帮我生成一个海浪拍打岩石的视频
🤖 Agent → 调用 VideoGenTool → 后台生成 → 推送视频

你: 今天吃了火锅，好开心
🤖 Agent → (主动分享命中) → 调用 ImageGenTool → 推送图片
```

### 手动命令

| 命令 | 说明 |
|------|------|
| `/draw <提示词>` | 生成图片 |
| `/video <提示词>` | 生成视频 |
| `/optimize <提示词>` | 优化提示词 |

## 注意

- 视频生成是异步任务，提交后 Agent 会立即回复"已启动"，生成完成后自动推送
- 视频发送失败时会自动降级为链接
- 主动分享仅在 `proactive_enabled=true` 时生效
