import logging
import mimetypes
import uuid
from typing import Any, Optional

import requests

from open_webui.env import (
    XIANSOU_API_KEY,
    XIANSOU_ENABLED,
    XIANSOU_GATEWAY_URL,
    XIANSOU_TIMEOUT_SECONDS,
)

log = logging.getLogger(__name__)


class XianSouClient:
    def __init__(self):
        self.base_url = XIANSOU_GATEWAY_URL.rstrip("/")
        self.timeout = XIANSOU_TIMEOUT_SECONDS
        self.enabled = XIANSOU_ENABLED
        self.api_key = XIANSOU_API_KEY

    def _headers(self, user=None) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "X-Request-ID": f"owui_{uuid.uuid4().hex}",
            "X-Trace-ID": f"owui_trace_{uuid.uuid4().hex}",
        }

        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        if user is not None:
            headers["X-OpenWebUI-User-Id"] = getattr(user, "id", "")
            headers["X-OpenWebUI-User-Email"] = getattr(user, "email", "")
            headers["X-OpenWebUI-User-Role"] = getattr(user, "role", "")
            headers["X-OpenWebUI-User-Name"] = getattr(user, "name", "")

        return headers

    @staticmethod
    def _unwrap_payload(payload: Any) -> Any:
        if isinstance(payload, dict) and "data" in payload:
            return payload.get("data")
        return payload

    def _request(self, method: str, path: str, **kwargs) -> Any:
        if not self.enabled:
            raise RuntimeError("先搜AI 适配层未启用")

        url = f"{self.base_url}{path}"
        response = requests.request(method, url, timeout=self.timeout, **kwargs)
        response.raise_for_status()
        if "application/json" in response.headers.get("content-type", ""):
            return response.json()
        return response.text

    def chat(self, payload: dict[str, Any], user=None) -> dict[str, Any]:
        body = self._request(
            "POST",
            "/api/v1/chat",
            headers={**self._headers(user), "Content-Type": "application/json"},
            json=payload,
        )
        return self._unwrap_payload(body)

    def get_task(self, task_id: str, user=None) -> dict[str, Any]:
        body = self._request(
            "GET",
            f"/api/v1/tasks/{task_id}",
            headers=self._headers(user),
        )
        return self._unwrap_payload(body)

    def upload_file(
        self,
        *,
        file_path: str,
        filename: str,
        user=None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        metadata = metadata or {}
        content_type = metadata.get("content_type") or mimetypes.guess_type(filename)[0]
        form_data = {
            "brand": metadata.get("brand", "") or "",
            "product_type": metadata.get("product_type", "") or "",
            "source": metadata.get("source", "openwebui_upload"),
            "version": metadata.get("version", "") or "",
        }

        with open(file_path, "rb") as file_handle:
            body = self._request(
                "POST",
                "/api/v1/upload",
                headers=self._headers(user),
                data=form_data,
                files={
                    "file": (
                        filename,
                        file_handle,
                        content_type or "application/octet-stream",
                    )
                },
            )

        return self._unwrap_payload(body)


xiansou_client = XianSouClient()
