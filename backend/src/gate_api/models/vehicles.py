from datetime import date, datetime

from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from gate_api.models.base import Base, created_at_column

CATEGORIES = ("staff", "student", "other")
VEHICLE_STATUSES = ("active", "inactive", "blocked")


class RegisteredVehicle(Base):
    __tablename__ = "registered_vehicles"
    __table_args__ = (
        CheckConstraint("plate ~ '^[A-Z0-9]{4,11}$'", name="plate_format"),
        CheckConstraint("category IN ('staff', 'student', 'other')", name="category"),
        CheckConstraint("status IN ('active', 'inactive', 'blocked')", name="status"),
        Index(
            "ix_registered_vehicles_plate_trgm",
            "plate",
            postgresql_using="gin",
            postgresql_ops={"plate": "gin_trgm_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    plate: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    owner_name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str | None] = mapped_column(Text)
    valid_until: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")
    block_reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_column()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    created_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"))
