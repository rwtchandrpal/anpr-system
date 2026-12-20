from datetime import datetime

from sqlalchemy import REAL, DateTime, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from gate_api.models.base import Base


class Camera(Base):
    """A camera fed by a worker. Its heartbeat drives the camera-offline warning (PRD G-9)."""

    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str | None] = mapped_column(Text)  # display only; credentials stay in .env
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fps: Mapped[float | None] = mapped_column(REAL())
    queue_size: Mapped[int | None] = mapped_column(Integer)
    worker_run_id: Mapped[str | None] = mapped_column(Text)
