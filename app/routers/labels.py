"""CRUD меток."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.deps import get_db, page_query
from app.schemas.common import Page
from app.schemas.label import LabelCreate, LabelRead, LabelUpdate
from app.services import labels as label_service

router = APIRouter(prefix="/labels", tags=["labels"])


@router.post("", response_model=LabelRead, status_code=201)
def create_label(payload: LabelCreate, session: Session = Depends(get_db)) -> LabelRead:
    return LabelRead.model_validate(label_service.create_label(session, payload))


@router.get("", response_model=Page[LabelRead])
def list_labels(
    session: Session = Depends(get_db),
    pager: tuple[int, int] = Depends(page_query),
    q: str | None = Query(default=None, max_length=40),
) -> Page[LabelRead]:
    page, page_size = pager
    rows, total = label_service.list_labels(session, page=page, page_size=page_size, q=q)
    return Page(
        items=[LabelRead.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{label_id}", response_model=LabelRead)
def get_label(label_id: int, session: Session = Depends(get_db)) -> LabelRead:
    return LabelRead.model_validate(label_service.get_label(session, label_id))


@router.patch("/{label_id}", response_model=LabelRead)
def update_label(
    label_id: int,
    payload: LabelUpdate,
    session: Session = Depends(get_db),
) -> LabelRead:
    return LabelRead.model_validate(label_service.update_label(session, label_id, payload))


@router.delete("/{label_id}", status_code=204, response_class=Response)
def delete_label(label_id: int, session: Session = Depends(get_db)) -> Response:
    label_service.delete_label(session, label_id)
    return Response(status_code=204)
