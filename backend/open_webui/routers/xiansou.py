import logging
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from open_webui.internal.db import get_session
from open_webui.models.files import File as OpenWebUIFile
from open_webui.models.knowledge import Knowledge, KnowledgeFile
from open_webui.models.xiansou_sync import (
    XianSouKnowledgeSyncModel,
    XianSouKnowledgeSyncs,
)
from open_webui.storage.provider import Storage
from open_webui.utils.auth import get_admin_user, get_verified_user
from open_webui.utils.xiansou_client import xiansou_client

log = logging.getLogger(__name__)

router = APIRouter()


class XianSouChatRequest(BaseModel):
    messages: list[dict[str, Any]]
    chat_id: Optional[str] = None
    mode: str = "hybrid"
    retrieval_filters: Optional[dict[str, Any]] = None


class XianSouChatResponse(BaseModel):
    content: str
    structured_result: Optional[dict[str, Any]] = None
    raw: Optional[dict[str, Any]] = None


class XianSouTaskResponse(BaseModel):
    task_id: str
    document_id: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    artifacts: Optional[list[dict[str, Any]] | dict[str, Any]] = None


class XianSouKnowledgeSyncRequest(BaseModel):
    knowledge_id: str
    source: str = "openwebui_knowledge"


class XianSouKnowledgeSyncStatusResponse(BaseModel):
    knowledge_id: str
    items: list[XianSouKnowledgeSyncModel]


def _build_chat_payload(payload: XianSouChatRequest) -> dict[str, Any]:
    return {
        "messages": [
            {
                "role": message.get("role"),
                "content": message.get("content", ""),
            }
            for message in payload.messages
            if message.get("role") in {"system", "user", "assistant"}
        ],
        "mode": payload.mode,
        "retrieval_filters": payload.retrieval_filters,
    }


def _extract_task_payload(raw: dict[str, Any]) -> XianSouTaskResponse:
    data = raw.get("data", raw) if isinstance(raw, dict) else {}
    artifacts = data.get("artifacts") or data.get("artifact_summary") or {}
    return XianSouTaskResponse(
        task_id=data.get("task_id", ""),
        document_id=data.get("document_id"),
        status=data.get("status", "unknown"),
        error_message=data.get("error_message") or data.get("last_error"),
        artifacts=artifacts,
    )


@router.post("/chat", response_model=XianSouChatResponse)
def chat(
    payload: XianSouChatRequest,
    user=Depends(get_verified_user),
):
    try:
        data = xiansou_client.chat(_build_chat_payload(payload), user=user)
        return XianSouChatResponse(
            content=data.get("answer", ""),
            structured_result=data.get("parser_result"),
            raw=data,
        )
    except Exception as exc:
        log.exception("先搜AI 聊天转发失败")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"先搜AI 聊天服务调用失败: {exc}",
        )


@router.post("/upload")
async def upload(
    file: UploadFile = File(...),
    brand: Optional[str] = Form(None),
    product_type: Optional[str] = Form(None),
    source: Optional[str] = Form(None),
    version: Optional[str] = Form(None),
    user=Depends(get_verified_user),
):
    temp_path = Storage.upload_file(file.file, file.filename, {})[1]
    try:
        data = xiansou_client.upload_file(
            file_path=temp_path,
            filename=file.filename,
            user=user,
            metadata={
                "brand": brand,
                "product_type": product_type,
                "source": source or "openwebui_upload",
                "version": version,
                "content_type": file.content_type,
            },
        )
        return {
            "filename": file.filename,
            "task_id": data.get("task_id"),
            "document_id": data.get("document_id"),
            "status": data.get("status", "queued"),
        }
    except Exception as exc:
        log.exception("先搜AI 上传转发失败")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"先搜AI 上传服务调用失败: {exc}",
        )
    finally:
        try:
            Storage.delete_file(temp_path)
        except Exception:
            pass


@router.get("/tasks/{task_id}", response_model=XianSouTaskResponse)
def task_status(task_id: str, user=Depends(get_verified_user)):
    try:
        raw = xiansou_client.get_task(task_id, user=user)
        return _extract_task_payload(raw)
    except Exception as exc:
        log.exception("先搜AI 任务状态查询失败")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"先搜AI 任务状态查询失败: {exc}",
        )


@router.post("/knowledge/sync", response_model=XianSouKnowledgeSyncStatusResponse)
def sync_knowledge(
    payload: XianSouKnowledgeSyncRequest,
    user=Depends(get_admin_user),
    db: Session = Depends(get_session),
):
    knowledge = db.query(Knowledge).filter(Knowledge.id == payload.knowledge_id).first()
    if knowledge is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="知识库不存在",
        )

    rows = (
        db.query(KnowledgeFile, OpenWebUIFile)
        .join(OpenWebUIFile, OpenWebUIFile.id == KnowledgeFile.file_id)
        .filter(KnowledgeFile.knowledge_id == payload.knowledge_id)
        .all()
    )

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="知识库下没有已挂载文件",
        )

    results: list[XianSouKnowledgeSyncModel] = []
    for knowledge_file, file_model in rows:
        try:
            file_path = file_model.path or (file_model.meta or {}).get("path")
            if not file_path:
                raise RuntimeError("文件缺少可读取路径")

            resolved_path = Storage.get_file(file_path)
            upload_result = xiansou_client.upload_file(
                file_path=resolved_path,
                filename=file_model.filename,
                user=user,
                metadata={
                    "source": payload.source,
                    "version": knowledge.name,
                    "content_type": (file_model.meta or {}).get("content_type"),
                },
            )

            results.append(
                XianSouKnowledgeSyncs.upsert_sync(
                    knowledge_id=payload.knowledge_id,
                    file_id=file_model.id,
                    user_id=user.id,
                    document_id=upload_result.get("document_id"),
                    task_id=upload_result.get("task_id"),
                    status=upload_result.get("status", "queued"),
                    error_message=None,
                    db=db,
                )
            )
        except Exception as exc:
            log.exception("知识库挂载同步失败")
            results.append(
                XianSouKnowledgeSyncs.upsert_sync(
                    knowledge_id=payload.knowledge_id,
                    file_id=file_model.id,
                    user_id=user.id,
                    document_id=None,
                    task_id=None,
                    status="failed",
                    error_message=str(exc),
                    db=db,
                )
            )

    return XianSouKnowledgeSyncStatusResponse(
        knowledge_id=payload.knowledge_id,
        items=[item for item in results if item is not None],
    )


@router.get(
    "/knowledge/{knowledge_id}/status",
    response_model=XianSouKnowledgeSyncStatusResponse,
)
def knowledge_status(
    knowledge_id: str,
    user=Depends(get_admin_user),
    db: Session = Depends(get_session),
):
    items = XianSouKnowledgeSyncs.get_by_knowledge_id(knowledge_id, db=db)
    return XianSouKnowledgeSyncStatusResponse(knowledge_id=knowledge_id, items=items)
