"""Операции с метками."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Label
from app.schemas.label import LabelCreate, LabelUpdate
from app.services.support import assign_fields, folded, require, save, slice_page

logger = logging.getLogger("taskflow.labels")


def create_label(session: Session, data: LabelCreate) -> Label:
    label = Label(name=data.name, color=data.color)
    session.add(label)
    save(session)
    logger.info("создана метка id=%s name=%s", label.id, label.name)
    return label


def get_label(session: Session, label_id: int) -> Label:
    return require(session, Label, label_id, "Метка не найдена")


def list_labels(
    session: Session,
    *,
    page: int,
    page_size: int,
    q: str | None,
) -> tuple[list[Label], int]:
    stmt = select(Label).order_by(Label.id.desc())
    if q:
        stmt = stmt.where(folded(session, Label.name).like(f"%{q.lower()}%"))
    logger.debug("список меток q=%s page=%s", q, page)
    return slice_page(session, stmt, page, page_size)


def update_label(session: Session, label_id: int, data: LabelUpdate) -> Label:
    label = get_label(session, label_id)
    assign_fields(label, data.model_dump(exclude_unset=True))
    save(session)
    logger.info("обновлена метка id=%s", label.id)
    return label


def delete_label(session: Session, label_id: int) -> None:
    label = get_label(session, label_id)
    session.delete(label)
    save(session)
    logger.info("удалена метка id=%s", label_id)
