import asyncio
import time

import aiohttp

from .base import GenerateResult


DURATION_FRAME_MAP = {3: 81, 5: 121, 10: 241, 18: 441}


class AgnesProvider:
    BASE_URL = "https://apihub.agnes-ai.com/v1"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def chat(
        self, prompt: str, system: str = "", model: str = "agnes-2.0-flash"
    ) -> str:
        session = await self._get_session()
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        async with session.post(
            f"{self.BASE_URL}/chat/completions",
            json=payload,
            headers=self._headers(),
        ) as resp:
            if resp.status != 200:
                error_text = await resp.text()
                raise Exception(f"Agnes chat API error ({resp.status}): {error_text}")
            data = await resp.json()
            return data["choices"][0]["message"]["content"]

    async def generate_image(
        self,
        prompt: str,
        model: str = "agnes-image-2.1-flash",
        size: str = "1024x1024",
    ) -> GenerateResult:
        session = await self._get_session()
        payload = {
            "model": model,
            "prompt": prompt,
            "size": size,
        }
        async with session.post(
            f"{self.BASE_URL}/images/generations",
            json=payload,
            headers=self._headers(),
        ) as resp:
            if resp.status != 200:
                error_text = await resp.text()
                return GenerateResult(
                    success=False, data=None, content_type="image", error=error_text
                )
            data = await resp.json()

        image_url = data.get("data", [{}])[0].get("url", "")
        if not image_url:
            return GenerateResult(
                success=False,
                data=None,
                content_type="image",
                error="No image URL returned",
            )

        async with session.get(image_url) as img_resp:
            if img_resp.status != 200:
                return GenerateResult(
                    success=False,
                    data=None,
                    content_type="image",
                    error=f"Failed to download image: {img_resp.status}",
                )
            img_bytes = await img_resp.read()

        return GenerateResult(success=True, data=img_bytes, content_type="image")

    async def generate_video(
        self,
        prompt: str,
        model: str = "agnes-video-v2.0",
        duration_sec: int = 5,
        max_wait: int = 180,
    ) -> GenerateResult:
        session = await self._get_session()
        num_frames = DURATION_FRAME_MAP.get(duration_sec, 121)
        auto_wait = max(180, duration_sec * 30)
        max_wait = max(max_wait, auto_wait)
        payload = {
            "model": model,
            "prompt": prompt,
            "num_frames": num_frames,
            "frame_rate": 24,
        }
        async with session.post(
            f"{self.BASE_URL}/videos",
            json=payload,
            headers=self._headers(),
        ) as resp:
            if resp.status != 200:
                error_text = await resp.text()
                return GenerateResult(
                    success=False, data=None, content_type="video", error=error_text
                )
            data = await resp.json()
            video_id = data.get("video_id") or data.get("id")
            if not video_id:
                return GenerateResult(
                    success=False,
                    data=None,
                    content_type="video",
                    error="No video ID returned",
                )

        poll_url = f"{self.BASE_URL.replace('/v1', '')}/agnesapi?video_id={video_id}"
        start = time.time()
        while time.time() - start < max_wait:
            await asyncio.sleep(5)
            async with session.get(
                poll_url,
                headers=self._headers(),
            ) as poll_resp:
                if poll_resp.status != 200:
                    continue
                poll_data = await poll_resp.json()
                status = poll_data.get("status", "")

            if status in ("completed", "success", "succeeded"):
                video_url = (
                    poll_data.get("remixed_from_video_id")
                    or poll_data.get("video_url")
                    or poll_data.get("url", "")
                )
                if video_url:
                    return GenerateResult(
                        success=True, data=video_url, content_type="video"
                    )
            elif status in ("failed", "error"):
                error = poll_data.get("error", "Unknown error")
                return GenerateResult(
                    success=False, data=None, content_type="video", error=error
                )

        return GenerateResult(
            success=False,
            data=None,
            content_type="video",
            error=f"Timeout after {max_wait}s",
        )

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
