"""QR pass creation and single-use validation helpers."""

import base64
from datetime import date, datetime, timezone
from io import BytesIO
from uuid import UUID

import qrcode
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Pass


def make_qr_data_url(token: UUID) -> str:
    image = qrcode.make(str(token))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def validate_pass(db: Session, token: UUID) -> Pass:
    """Lock and consume a pass exactly once within the caller's transaction."""
    item = db.scalar(
        select(Pass)
        .options(joinedload(Pass.user))
        .where(Pass.qr_token == token)
        .with_for_update(of=Pass)
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Pass token was not found")
    if item.is_used:
        raise HTTPException(status_code=409, detail="This pass has already been used")
    if item.valid_until < date.today():
        raise HTTPException(status_code=410, detail="This pass has expired")
    item.is_used = True
    item.used_at = datetime.now(timezone.utc)
    db.flush()
    return item
