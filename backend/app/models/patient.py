from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database.db import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)

    first_name = Column(String(100), nullable=False)

    last_name = Column(String(100), nullable=False)

    gender = Column(String(20), nullable=False)

    date_of_birth = Column(String(20), nullable=False)

    phone = Column(String(20), unique=True)

    email = Column(String(150), unique=True)

    height_cm = Column(Integer)

    weight_kg = Column(Integer)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )