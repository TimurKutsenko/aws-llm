from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from uuid import UUID

BaseDeclarative = declarative_base()


class MessageLogs(BaseDeclarative):
    __tablename__ = "message_logs"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    prompt: Mapped[str] = mapped_column()
    response: Mapped[str] = mapped_column()

