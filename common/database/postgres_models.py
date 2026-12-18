from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Literal, NotRequired, TypedDict
from uuid import UUID, uuid4

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Column,
    Enum,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    false,
    literal_column,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, CITEXT, JSONB
from sqlalchemy.dialects.postgresql import UUID as SAUUID
from sqlalchemy.orm import Mapped
from sqlalchemy.sql.functions import now
from sqlmodel import Field, Relationship, SQLModel, col, func

from common.templates.name_normalisation import (
    TEMPLATE_NAME_TRIM_CHARS_SQL,
    USER_TEMPLATE_NORMALISED_NAME_UNIQUE_INDEX,
)


class DialogueEntry(TypedDict):
    confidence: NotRequired[float]
    speaker: str
    text: str
    start_time: float
    end_time: float


# Create factory functions for columns to avoid reusing column objects
def created_datetime_column(*, index: bool = False) -> Column[datetime]:
    return Column(TIMESTAMP(timezone=True), nullable=False, server_default=now(), default=None, index=index)


def updated_datetime_column() -> Column[datetime]:
    return Column(TIMESTAMP(timezone=True), nullable=False, server_default=now(), default=None)


class BaseTableMixin(SQLModel):
    # Note, we can't add created/updated_datetime Columns here, as each table needs its own instance of these Columns

    model_config = SQLModel.model_config.copy()
    model_config["from_attributes"] = True

    id: UUID = Field(
        default_factory=uuid4, primary_key=True, sa_column_kwargs={"server_default": func.gen_random_uuid()}
    )


class JobStatus(StrEnum):
    AWAITING_START = auto()
    IN_PROGRESS = auto()
    COMPLETED = auto()
    FAILED = auto()


class ContentSource(StrEnum):
    MANUAL_EDIT = auto()
    AI_EDIT = auto()
    INITIAL_GENERATION = auto()


class MinuteVersion(BaseTableMixin, table=True):
    __tablename__ = "minute_version"
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)
    minute_id: UUID = Field(foreign_key="minute.id", ondelete="CASCADE")
    minute: Mapped[Minute] = Relationship(back_populates="minute_versions")
    html_content: str = Field(default="", sa_column_kwargs={"server_default": ""})
    guardrail_results: Mapped[list[GuardrailResult]] = Relationship(
        back_populates="minute_version", cascade_delete=True
    )
    status: JobStatus = Field(
        default=JobStatus.AWAITING_START, sa_column_kwargs={"server_default": JobStatus.AWAITING_START.name}
    )
    error: str | None = None
    template_prompt_version: str | None = Field(default=None, nullable=True)
    ai_edit_instructions: str | None = Field(
        default=None, description="If the content source is an AI edit, store the instruction here"
    )

    content_source: ContentSource = Field(
        default=ContentSource.INITIAL_GENERATION,
        sa_column_kwargs={"server_default": ContentSource.INITIAL_GENERATION.name},
    )


class Minute(BaseTableMixin, table=True):
    __tablename__ = "minute"
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)
    transcription_id: UUID = Field(foreign_key="transcription.id", ondelete="CASCADE")
    transcription: Mapped[Transcription] = Relationship(back_populates="minutes")
    template_name: str = Field(default="General")
    user_template_id: UUID | None = Field(
        foreign_key="user_template.id", nullable=True, ondelete="SET NULL", default=None
    )
    user_template: UserTemplate = Relationship(back_populates="minutes")
    agenda: str | None = Field(nullable=True, default=None)
    minute_versions: Mapped[list[MinuteVersion]] = Relationship(
        back_populates="minute",
        cascade_delete=True,
        sa_relationship_kwargs={"order_by": col(MinuteVersion.created_datetime).desc()},
    )


class Organisation(BaseTableMixin, table=True):
    __tablename__ = "organisation"
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)
    name: str = Field(unique=True)
    allowed_domains: list[str] = Field(
        default_factory=list, sa_column=Column(ARRAY(Text), nullable=False, server_default=text("ARRAY[]::TEXT[]"))
    )
    users: list[User] = Relationship(back_populates="organisation")


# Main models with table=True for DB tables
class UserRole(StrEnum):
    STANDARD_USER = auto()
    LOCAL_AUTHORITY_ADMIN = auto()
    MHCLG_SUPPORT_ADMIN = auto()


class User(BaseTableMixin, table=True):
    __tablename__ = "user"
    subject_id: str | None = Field(default=None, nullable=True, unique=True)
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)
    accepted_tou: bool = Field(
        default=False,
        sa_column=Column(
            Boolean,
            nullable=False,
            server_default=false(),
        ),
    )
    last_login: datetime = Field(
        default_factory=lambda: datetime.now(UTC), sa_column=Column(TIMESTAMP(timezone=True), nullable=False)
    )

    first_login: datetime | None = Field(default=None, sa_column=Column(TIMESTAMP(timezone=True), nullable=True))
    name: str | None = Field(default=None, nullable=True)
    email: str = Field(sa_column=Column(CITEXT, nullable=False, unique=True))
    evaluation_id: str | None = Field(default=None, nullable=True, unique=True)
    data_retention_days: int = Field(default=30)
    transcriptions: list[Transcription] = Relationship(back_populates="user")
    roles: list[UserRole] = Field(
        default_factory=lambda: [UserRole.STANDARD_USER],
        sa_column=Column(
            ARRAY(Enum(UserRole, name="userrole")),
            nullable=False,
            server_default=text("ARRAY['STANDARD_USER']::userrole[]"),
        ),
    )
    organisation_id: UUID | None = Field(
        default=None,
        sa_column=Column(SAUUID, ForeignKey("organisation.id"), nullable=True),
    )
    organisation: Organisation | None = Relationship(back_populates="users")
    needs_to_update_sub: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, server_default=false()),
    )


class UserAuthEmail(BaseTableMixin, table=True):
    __tablename__ = "user_auth_email"

    user_id: UUID = Field(foreign_key="user.id", ondelete="CASCADE", nullable=False)
    email: str = Field(sa_column=Column(CITEXT, nullable=False, unique=True))


class RecordingSource(StrEnum):
    """How the audio reached us. Null on recordings created before this was captured."""

    LIVE_RECORDING = auto()
    DIRECT_UPLOAD = auto()


class Recording(BaseTableMixin, table=True):
    __tablename__ = "recording"
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    user_id: UUID = Field(foreign_key="user.id", nullable=False)
    s3_file_key: str
    source: RecordingSource | None = Field(
        default=None, sa_column=Column(Enum(RecordingSource, name="recordingsource"), nullable=True)
    )
    file_created_at: datetime | None = Field(default=None, sa_column=Column(TIMESTAMP(timezone=True), nullable=True))
    transcription_id: UUID | None = Field(default=None, foreign_key="transcription.id", ondelete="SET NULL", index=True)
    transcription: Transcription = Relationship(back_populates="recordings")


class Chat(BaseTableMixin, table=True):
    __tablename__ = "chat"
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)
    transcription_id: UUID = Field(foreign_key="transcription.id", ondelete="CASCADE")
    transcription: Mapped[Transcription] = Relationship(back_populates="chat")
    user_content: str = Field(default=None)
    assistant_content: str | None = Field(default=None)
    status: JobStatus = Field(
        default=JobStatus.AWAITING_START, sa_column_kwargs={"server_default": JobStatus.AWAITING_START.name}
    )
    error: str | None = Field(default=None)


class TranscriptionFailureReason(StrEnum):
    """Why a transcription failed. Set alongside JobStatus.FAILED and null on anything that has not failed."""

    NO_SPEECH_DETECTED = auto()
    ERROR = auto()


class Transcription(BaseTableMixin, table=True):
    __tablename__ = "transcription"
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)
    title: str | None = Field(default=None)
    dialogue_entries: list[DialogueEntry] | None = Field(default=None, sa_column=Column(JSONB))
    status: JobStatus = Field(
        default=JobStatus.AWAITING_START, sa_column_kwargs={"server_default": JobStatus.AWAITING_START.name}
    )
    error: str | None = Field(default=None)
    failure_reason: TranscriptionFailureReason | None = Field(
        default=None,
        sa_column=Column(Enum(TranscriptionFailureReason, name="transcriptionfailurereason"), nullable=True),
    )
    user: User | None = Relationship(back_populates="transcriptions")
    user_id: UUID | None = Field(default=None, foreign_key="user.id")
    # metadata fields:
    date_of_recording: datetime | None = Field(default=None)
    client_date_of_birth: datetime | None = Field(default=None)
    client_name: str | None = Field(default=None)
    case_id: str | None = Field(default=None)

    minutes: list[Minute] = Relationship(
        back_populates="transcription",
        cascade_delete=True,
        sa_relationship_kwargs={"order_by": col(Minute.created_datetime).desc()},
    )

    # Kept old minute versions so we can migrate them
    legacy_minute_versions: list[dict] | None = Field(sa_column=Column(name="minute_versions", type_=JSONB), default=[])

    recordings: Mapped[list[Recording]] = Relationship(
        back_populates="transcription",
        sa_relationship_kwargs={"order_by": col(Recording.created_datetime).desc()},
    )
    chat: list[Chat] = Relationship(
        back_populates="transcription",
        cascade_delete=True,
        sa_relationship_kwargs={"order_by": col(Chat.created_datetime).desc()},
    )


class TemplateType(StrEnum):
    DOCUMENT = auto()
    FORM = auto()


class TemplateQuestion(BaseTableMixin, table=True):
    __tablename__ = "template_question"

    position: int
    title: str
    description: str
    format_instructions: str = Field(default="", sa_column_kwargs={"server_default": ""})

    user_template_id: UUID = Field(foreign_key="user_template.id", ondelete="CASCADE")
    user_template: UserTemplate = Relationship(back_populates="questions")


class UserTemplate(BaseTableMixin, table=True):
    """A template owned by one user or organisation.

    For organisational templates, created_by identifies the author. Individual
    templates use user_id to identify their creator and leave created_by empty.
    """

    __tablename__ = "user_template"
    __table_args__ = (
        Index(
            USER_TEMPLATE_NORMALISED_NAME_UNIQUE_INDEX,
            "user_id",
            literal_column(f"lower(btrim(name::text, {TEMPLATE_NAME_TRIM_CHARS_SQL}))"),
            unique=True,
        ),
        CheckConstraint("num_nonnulls(user_id, organisation_id) = 1", name="ck_user_template_exactly_one_owner"),
    )
    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    created_by: UUID | None = Field(default=None, foreign_key="user.id")
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)

    name: str
    content: str
    description: str = ""
    heading: str = Field(default="", sa_column_kwargs={"server_default": ""})

    type: TemplateType = Field(
        default=TemplateType.DOCUMENT,
        nullable=False,
        sa_column_kwargs={"server_default": "DOCUMENT"},
    )

    user_id: UUID | None = Field(default=None, foreign_key="user.id")
    organisation_id: UUID | None = Field(default=None, foreign_key="organisation.id")

    minutes: list[Minute] = Relationship(back_populates="user_template")

    questions: Mapped[list[TemplateQuestion]] = Relationship(
        back_populates="user_template",
        passive_deletes="all",
        sa_relationship_kwargs={"order_by": TemplateQuestion.position},
    )


class GuardrailResult(BaseTableMixin, table=True):
    __tablename__ = "guardrail_result"

    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)

    minute_version_id: UUID | None = Field(
        default=None,
        foreign_key="minute_version.id",
        ondelete="CASCADE",
    )
    minute_version: MinuteVersion = Relationship(back_populates="guardrail_results")

    passed: bool = Field(description="Whether the guardrail check passed")
    score: float | None = Field(
        default=None,
        description="Confidence score assigned by the guardrail check",
    )
    reasoning: str | None = Field(
        default=None,
        description="Reasoning behind the guardrail result",
    )
    error: str | None = Field(
        default=None,
        description="Error message if the guardrail check failed",
    )
    failure_categories: Mapped[list[GuardrailFailureCategory]] = Relationship(
        back_populates="guardrail_result", cascade_delete=True
    )


class GuardrailFailureCategory(BaseTableMixin, table=True):
    __tablename__ = "guardrail_failure_category"

    created_datetime: datetime = Field(sa_column=created_datetime_column(), default=None)
    updated_datetime: datetime = Field(sa_column=updated_datetime_column(), default=None)

    guardrail_result_id: UUID | None = Field(
        default=None,
        foreign_key="guardrail_result.id",
        ondelete="CASCADE",
    )
    guardrail_result: GuardrailResult = Relationship(back_populates="failure_categories")

    category: str = Field(index=True, description="Failure category emitted by the guardrail")
    mode: str = Field(description="Specific failure mode within the category")
    explanation: str | None = Field(
        default=None,
        description="Evidence explaining this failure",
    )


class AnalyticsEventType(StrEnum):
    USER_INVITED = auto()
    USER_FIRST_AUTHENTICATED = auto()
    USER_DELETED = auto()
    AUDIO_UPLOAD_STARTED = auto()
    AUDIO_UPLOAD_COMPLETED = auto()
    SUMMARY_RECEIVED = auto()
    TRANSCRIPTION_RECEIVED = auto()
    TRANSCRIPTION_FAILED = auto()
    TRANSCRIPTION_EDIT_SUBMITTED = auto()
    SUMMARY_REQUESTED = auto()
    SUMMARY_EDIT_SUBMITTED = auto()
    SUMMARY_DOWNLOADED = auto()
    SUMMARY_COPIED = auto()
    TOU_ACCEPTED = auto()


class TranscriptionEditType(StrEnum):
    """The kind of edit made to a transcription, recorded as part of a TRANSCRIPTION_EDIT_SUBMITTED analytics event."""

    DIALOGUE_ENTRY = auto()
    # The two name edits differ only in scope: one occurrence of a speaker's name, or every occurrence of it.
    # Neither renames other speakers.
    SINGLE_INSTANCE_OF_NAME = auto()
    ALL_INSTANCES_OF_NAME = auto()


class SummaryEditType(StrEnum):
    """The kind of edit made to a summary, recorded as part of a SUMMARY_EDIT_SUBMITTED analytics event."""

    AI = auto()
    MANUAL = auto()


class SummaryCopyType(StrEnum):
    """How a summary reached the clipboard, recorded as part of a SUMMARY_COPIED analytics event."""

    BUTTON = auto()
    # A Ctrl/Cmd+C or context-menu copy of a selection inside the summary. A lower bound: not every route out of
    # the browser raises a `copy` event.
    NATIVE = auto()


ANALYTICS_EVENT_SOURCE_UNIQUE_CONSTRAINT = "uq_analytics_event_event_type_source_id"


class AnalyticsEventMetadata(TypedDict, total=False):
    """Optional detail stored in `AnalyticsEvent.event_metadata` for event-specific metadata."""

    audio_duration_seconds: float
    edit_type: TranscriptionEditType | SummaryEditType
    copy_type: SummaryCopyType
    recording_source: RecordingSource
    failure_reason: TranscriptionFailureReason
    # All stored as strings (rather than UUID) since event_metadata is opaque JSONB, not FK-backed.
    transcription_id: str
    minute_version_id: str
    template_id: str | None
    template_source: Literal["default", "custom"]


class AnalyticsEvent(BaseTableMixin, table=True):
    """Stores events with evaluation_id/recording_id as opaque IDs so they remain reportable after deletes."""

    __tablename__ = "analytics_event"
    __table_args__ = (UniqueConstraint("event_type", "source_id", name=ANALYTICS_EVENT_SOURCE_UNIQUE_CONSTRAINT),)

    occurred_datetime: datetime = Field(sa_column=created_datetime_column(index=True), default=None)
    event_type: AnalyticsEventType = Field(
        sa_column=Column(Enum(AnalyticsEventType, name="analyticseventtype"), nullable=False)
    )
    evaluation_id: str = Field(index=True)
    recording_id: UUID | None = Field(default=None, index=True)
    organisation_id: UUID | None = Field(default=None, index=True)
    # Idempotency key for events that may be retried for the same underlying object. Keep it separate from
    # recording_id, because a recording can legitimately generate multiple edit events. NULL means no de-duplication
    # is needed.
    source_id: UUID | None = Field(default=None)
    event_metadata: AnalyticsEventMetadata | None = Field(default=None, sa_column=Column(JSONB))
