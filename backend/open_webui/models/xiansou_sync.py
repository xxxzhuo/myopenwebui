import logging
import time
import uuid
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, String, Text
from sqlalchemy.orm import Session

from open_webui.internal.db import Base, get_db_context

log = logging.getLogger(__name__)


class XianSouKnowledgeSync(Base):
    __tablename__ = "xiansou_knowledge_sync"

    id = Column(String, primary_key=True, unique=True)
    knowledge_id = Column(String, nullable=False, index=True)
    file_id = Column(String, nullable=False, index=True)
    user_id = Column(String, nullable=False)

    document_id = Column(String, nullable=True)
    task_id = Column(String, nullable=True)
    status = Column(String, nullable=False, default="pending")
    error_message = Column(Text, nullable=True)

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class XianSouKnowledgeSyncModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    knowledge_id: str
    file_id: str
    user_id: str
    document_id: Optional[str] = None
    task_id: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    created_at: int
    updated_at: int


class XianSouKnowledgeSyncTable:
    def upsert_sync(
        self,
        *,
        knowledge_id: str,
        file_id: str,
        user_id: str,
        document_id: Optional[str] = None,
        task_id: Optional[str] = None,
        status: str = "pending",
        error_message: Optional[str] = None,
        db: Optional[Session] = None,
    ) -> Optional[XianSouKnowledgeSyncModel]:
        with get_db_context(db) as db:
            now = int(time.time())
            sync = (
                db.query(XianSouKnowledgeSync)
                .filter(
                    XianSouKnowledgeSync.knowledge_id == knowledge_id,
                    XianSouKnowledgeSync.file_id == file_id,
                )
                .first()
            )

            if sync is None:
                sync = XianSouKnowledgeSync(
                    id=str(uuid.uuid4()),
                    knowledge_id=knowledge_id,
                    file_id=file_id,
                    user_id=user_id,
                    created_at=now,
                    updated_at=now,
                )
                db.add(sync)

            sync.document_id = document_id
            sync.task_id = task_id
            sync.status = status
            sync.error_message = error_message
            sync.updated_at = now

            db.commit()
            db.refresh(sync)
            return XianSouKnowledgeSyncModel.model_validate(sync)

    def get_by_knowledge_id(
        self, knowledge_id: str, db: Optional[Session] = None
    ) -> list[XianSouKnowledgeSyncModel]:
        with get_db_context(db) as db:
            rows = (
                db.query(XianSouKnowledgeSync)
                .filter(XianSouKnowledgeSync.knowledge_id == knowledge_id)
                .order_by(XianSouKnowledgeSync.updated_at.desc())
                .all()
            )
            return [XianSouKnowledgeSyncModel.model_validate(row) for row in rows]


XianSouKnowledgeSyncs = XianSouKnowledgeSyncTable()
