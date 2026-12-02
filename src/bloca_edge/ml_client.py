from pathlib import Path

import aiofiles
import httpx

from bloca_edge.models import StrengthInput, StrengthResult, SurfaceResult


class MLClient:
    def __init__(self, base_url: str, api_key: str):
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "x-api-key": api_key,
            },
        )

        async def predict_strength(self, data: StrengthInput) -> StrengthResult:
            r = await self._client.post(
                "/predict/strength/", json=data.model_dump(mode="json")
            )
            r.raise_for_status()
            return StrengthResult.model_validate(r.json())

        async def predict_surface(self, image_path: Path) -> SurfaceResult:
            async with aiofiles.open(image_path, "rb") as f:
                content = await f.read()

            r = await self._client.post(
                "/predict/surface/",
                files={"file": (image_path.name, content, "image/jpeg")},
            )
            r.raise_for_status()
            return SurfaceResult.model_validate(r.json())

        async def close(self):
            await self._client.aclose()
