from __future__ import annotations
import os
from typing import Generator, List, Optional
import uuid
 
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
 
from sqlalchemy import (
    String, Date, DateTime, Boolean, Integer, Numeric, ForeignKey, Text, JSON, Enum, UniqueConstraint, CheckConstraint
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import dotenv

dotenv.load_dotenv()
 
class Base(DeclarativeBase):
    pass
 
 
def gen_uuid() -> str:
    return str(uuid.uuid4())
 
 
class AuditMixin:
    created_on: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    created_by: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    updated_on: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    updated_by: Mapped[Optional[str]] = mapped_column(String, nullable=True)
 
 
# ---------------- Shared helper entities ----------------
 
class EntityRef(Base, AuditMixin):
    __tablename__ = "entity_ref"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    entity_type: Mapped[str] = mapped_column(String, nullable=False)
    entity_id: Mapped[str] = mapped_column(String, nullable=False)
 
    __table_args__ = (
        UniqueConstraint("entity_type", "entity_id", name="uq_entityref_type_id"),
    )
 
 
# ---------------- People / Teams ----------------
 
class Employee(Base, AuditMixin):
    __tablename__ = "employee"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String, unique=True)
    role: Mapped[Optional[str]] = mapped_column(String)
    slack_username: Mapped[Optional[str]] = mapped_column(String, unique=True)
    joining_date: Mapped[Optional[Date]] = mapped_column(Date)
    compensation: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    team: Mapped[Optional[str]] = mapped_column(String)
    skills: Mapped[Optional[str]] = mapped_column(Text)
 
 
class PerformanceMetric(Base, AuditMixin):
    __tablename__ = "performance_metric"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    metric_name: Mapped[str] = mapped_column(String, nullable=False)
    method: Mapped[Optional[str]] = mapped_column(String)
    data_source: Mapped[Optional[str]] = mapped_column(String)
    weight: Mapped[Optional[Numeric]] = mapped_column(Numeric(5, 2))
    min_score: Mapped[Optional[Numeric]] = mapped_column(Numeric(10, 2))
    max_score: Mapped[Optional[Numeric]] = mapped_column(Numeric(10, 2))
 
 
class TeamPerformance(Base, AuditMixin):
    __tablename__ = "team_performance"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    employee_id: Mapped[str] = mapped_column(ForeignKey("employee.id", ondelete="RESTRICT"), nullable=False)
    metric_id: Mapped[str] = mapped_column(ForeignKey("performance_metric.id", ondelete="RESTRICT"), nullable=False)
 
    period_start: Mapped[Optional[Date]] = mapped_column(Date)
    period_end: Mapped[Optional[Date]] = mapped_column(Date)
 
    data_value: Mapped[Optional[str]] = mapped_column(String)
    data_value_ts: Mapped[Optional[str]] = mapped_column(Text)
    score: Mapped[Optional[Numeric]] = mapped_column(Numeric(10, 2))
    comments: Mapped[Optional[str]] = mapped_column(Text)
 
    employee: Mapped[Employee] = relationship()
    metric: Mapped[PerformanceMetric] = relationship()
 
 
# ---------------- Multi-QA ----------------
 
class QaModal(Base, AuditMixin):
    __tablename__ = "qa_modal"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    title: Mapped[Optional[str]] = mapped_column(String)
    subtitle: Mapped[Optional[str]] = mapped_column(String)
    primary_question_id: Mapped[Optional[str]] = mapped_column(ForeignKey("qa_question.id", ondelete="SET NULL"))
 
    primary_question: Mapped[Optional["QaQuestion"]] = relationship(foreign_keys=[primary_question_id])
    questions: Mapped[List["QaQuestion"]] = relationship(
        back_populates="modal",
        foreign_keys="QaQuestion.modal_id",
    )
 
 
class QaQuestion(Base, AuditMixin):
    __tablename__ = "qa_question"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    modal_id: Mapped[Optional[str]] = mapped_column(ForeignKey("qa_modal.id", ondelete="CASCADE"))
    question: Mapped[str] = mapped_column(Text, nullable=False)
    ai_instruction: Mapped[Optional[str]] = mapped_column(Text)
    related_ref_id: Mapped[Optional[str]] = mapped_column(ForeignKey("entity_ref.id", ondelete="SET NULL"))
    latest_answer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("qa_answer.id", ondelete="SET NULL"))
    answer_updated_on: Mapped[Optional[Date]] = mapped_column(Date)
 
    modal: Mapped[Optional[QaModal]] = relationship(
        back_populates="questions",
        foreign_keys=[modal_id],
    )
    related_ref: Mapped[Optional[EntityRef]] = relationship(foreign_keys=[related_ref_id])
    latest_answer: Mapped[Optional["QaAnswer"]] = relationship(foreign_keys=[latest_answer_id])
    answers: Mapped[List["QaAnswer"]] = relationship(
        back_populates="question",
        foreign_keys="QaAnswer.question_id",
    )
 
 
class QaAnswer(Base, AuditMixin):
    __tablename__ = "qa_answer"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    question_id: Mapped[Optional[str]] = mapped_column(ForeignKey("qa_question.id", ondelete="CASCADE"))
    response_text: Mapped[Optional[str]] = mapped_column(Text)
 
    question: Mapped[Optional[QaQuestion]] = relationship(
        back_populates="answers",
        foreign_keys=[question_id],
    )
    facts: Mapped[List["Fact"]] = relationship(back_populates="answer")
 
 
class Fact(Base, AuditMixin):
    __tablename__ = "fact"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    answer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("qa_answer.id", ondelete="CASCADE"))
    key: Mapped[Optional[str]] = mapped_column(String)
    value: Mapped[Optional[str]] = mapped_column(String)
    unit: Mapped[Optional[str]] = mapped_column(String)
    timeseries_data: Mapped[Optional[str]] = mapped_column(Text)
    projection_logic: Mapped[Optional[str]] = mapped_column(Text)
 
    answer: Mapped[Optional[QaAnswer]] = relationship(back_populates="facts")
 
 
# ---------------- Funnels & Views ----------------
 
class View(Base, AuditMixin):
    __tablename__ = "view"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[Optional[str]] = mapped_column(String)
    title: Mapped[Optional[str]] = mapped_column(String)
    query: Mapped[Optional[str]] = mapped_column(Text)
    columns: Mapped[Optional[str]] = mapped_column(Text)
    related_table: Mapped[Optional[str]] = mapped_column(String)
    is_default: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)
 
 
class Funnel(Base, AuditMixin):
    __tablename__ = "funnel"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    title: Mapped[Optional[str]] = mapped_column(String)
    description: Mapped[Optional[str]] = mapped_column(Text)
    related_ref_id: Mapped[Optional[str]] = mapped_column(ForeignKey("entity_ref.id", ondelete="SET NULL"))
    top_count: Mapped[Optional[int]] = mapped_column(Integer)
    bottom_count: Mapped[Optional[int]] = mapped_column(Integer)
    total_steps: Mapped[Optional[int]] = mapped_column(Integer)
 
    related_ref: Mapped[Optional[EntityRef]] = relationship()
    steps: Mapped[List["FunnelStep"]] = relationship(back_populates="funnel")
 
 
class FunnelStep(Base, AuditMixin):
    __tablename__ = "funnel_step"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    funnel_id: Mapped[str] = mapped_column(ForeignKey("funnel.id", ondelete="CASCADE"), nullable=False)
    seq_no: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String)
    filter_query: Mapped[Optional[str]] = mapped_column(Text)
    item_count: Mapped[Optional[int]] = mapped_column(Integer)
    progress_comment: Mapped[Optional[str]] = mapped_column(Text)
    view_id: Mapped[Optional[str]] = mapped_column(ForeignKey("view.id", ondelete="SET NULL"))
 
    __table_args__ = (UniqueConstraint("funnel_id", "seq_no", name="uq_funnelstep_funnel_seq"),)
 
    funnel: Mapped[Funnel] = relationship(back_populates="steps")
    view: Mapped[Optional[View]] = relationship()
 
 
# ---------------- COS / Tasking / Chat ----------------
 
class CosConfig(Base, AuditMixin):
    __tablename__ = "cos_config"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[Optional[str]] = mapped_column(String)
    photo_url: Mapped[Optional[str]] = mapped_column(String)
    language: Mapped[Optional[str]] = mapped_column(String)
 
 
class Task(Base, AuditMixin):
    __tablename__ = "task"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    completion_status: Mapped[Optional[str]] = mapped_column(String)
    assigned_to: Mapped[Optional[str]] = mapped_column(ForeignKey("employee.id", ondelete="SET NULL"))
    due_date: Mapped[Optional[Date]] = mapped_column(Date)
    priority: Mapped[Optional[str]] = mapped_column(String)
    related_ref_id: Mapped[Optional[str]] = mapped_column(ForeignKey("entity_ref.id", ondelete="SET NULL"))
    parent_task_id: Mapped[Optional[str]] = mapped_column(ForeignKey("task.id", ondelete="SET NULL"))
    sprint_id: Mapped[Optional[str]] = mapped_column(ForeignKey("sprint.id", ondelete="SET NULL"))
    product_id: Mapped[Optional[str]] = mapped_column(ForeignKey("product.id", ondelete="SET NULL"))
    feature_id: Mapped[Optional[str]] = mapped_column(ForeignKey("feature.id", ondelete="SET NULL"))
 
    assignee: Mapped[Optional[Employee]] = relationship(foreign_keys=[assigned_to])
    related_ref: Mapped[Optional[EntityRef]] = relationship()
    parent: Mapped[Optional["Task"]] = relationship(remote_side=[id])
    sprint: Mapped[Optional["Sprint"]] = relationship()
    product: Mapped[Optional["Product"]] = relationship()
    feature: Mapped[Optional["Feature"]] = relationship()
 
 
class ChatThread(Base, AuditMixin):
    __tablename__ = "chat_thread"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    messages: Mapped[List["ChatMessage"]] = relationship(back_populates="thread")
 
 
class ChatMessage(Base, AuditMixin):
    __tablename__ = "chat_message"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    is_sender_ai: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    thread_id: Mapped[str] = mapped_column(ForeignKey("chat_thread.id", ondelete="CASCADE"), nullable=False)
    reaction_emoji: Mapped[Optional[str]] = mapped_column(String)
    attachment_urls: Mapped[Optional[str]] = mapped_column(Text)
    viewed_once: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sender_employee_id: Mapped[Optional[str]] = mapped_column(ForeignKey("employee.id", ondelete="SET NULL"))
 
    thread: Mapped[ChatThread] = relationship(back_populates="messages")
    sender: Mapped[Optional[Employee]] = relationship()
 
 
class Notification(Base, AuditMixin):
    __tablename__ = "notification"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    deeplink: Mapped[Optional[str]] = mapped_column(String)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employee.id", ondelete="CASCADE"), nullable=False)
 
    employee: Mapped[Employee] = relationship()
 
 
# ---------------- Hiring ----------------
 
class HiringPipeline(Base, AuditMixin):
    __tablename__ = "hiring_pipeline"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    role_name: Mapped[str] = mapped_column(String, nullable=False)
    priority: Mapped[Optional[str]] = mapped_column(String)
    budget_low: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    budget_high: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    timeline: Mapped[Optional[str]] = mapped_column(String)
    employment_type: Mapped[Optional[str]] = mapped_column(String)
    timezone: Mapped[Optional[str]] = mapped_column(String)
    is_remote: Mapped[Optional[bool]] = mapped_column(Boolean)
    business_justification: Mapped[Optional[str]] = mapped_column(Text)
    skills: Mapped[Optional[str]] = mapped_column(Text)
 
    __table_args__ = (CheckConstraint("budget_low <= budget_high", name="ck_budget_low_le_high"),)
 
 
class Candidate(Base, AuditMixin):
    __tablename__ = "candidate"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String)
    phone: Mapped[Optional[str]] = mapped_column(String)
    linkedin: Mapped[Optional[str]] = mapped_column(String)
    github: Mapped[Optional[str]] = mapped_column(String)
    resume_url: Mapped[Optional[str]] = mapped_column(String)
    source: Mapped[Optional[str]] = mapped_column(String)
    pipeline_id: Mapped[Optional[str]] = mapped_column(ForeignKey("hiring_pipeline.id", ondelete="SET NULL"))
 
    pipeline: Mapped[Optional[HiringPipeline]] = relationship()
    rounds: Mapped[List["InterviewRound"]] = relationship(back_populates="candidate")
 
 
class InterviewRoundTemplate(Base, AuditMixin):
    __tablename__ = "interview_round_template"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    round_number: Mapped[Optional[int]] = mapped_column(Integer)
    title: Mapped[Optional[str]] = mapped_column(String)
    guidelines: Mapped[Optional[str]] = mapped_column(Text)
    question_bank: Mapped[Optional[str]] = mapped_column(Text)
 
 
class InterviewRound(Base, AuditMixin):
    __tablename__ = "interview_round"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidate.id", ondelete="CASCADE"), nullable=False)
    template_id: Mapped[Optional[str]] = mapped_column(ForeignKey("interview_round_template.id", ondelete="SET NULL"))
    assessor_employee_id: Mapped[Optional[str]] = mapped_column(ForeignKey("employee.id", ondelete="SET NULL"))
 
    candidate: Mapped[Candidate] = relationship(back_populates="rounds")
    template: Mapped[Optional[InterviewRoundTemplate]] = relationship()
    assessor: Mapped[Optional[Employee]] = relationship()
    responses: Mapped[List["InterviewResponse"]] = relationship(back_populates="round")
 
 
class InterviewResponse(Base, AuditMixin):
    __tablename__ = "interview_response"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
 
    round_id: Mapped[str] = mapped_column(ForeignKey("interview_round.id", ondelete="CASCADE"), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    interviewee_response: Mapped[Optional[str]] = mapped_column(Text)
    citation_url: Mapped[Optional[str]] = mapped_column(String)
 
    round: Mapped[InterviewRound] = relationship(back_populates="responses")
 
 
# ---------------- Devices / Assets ----------------
 
class Device(Base, AuditMixin):
    __tablename__ = "device"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    serial_number: Mapped[Optional[str]] = mapped_column(String, unique=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String)
    warranty_url: Mapped[Optional[str]] = mapped_column(String)
    po_url: Mapped[Optional[str]] = mapped_column(String)
    lifecycle_status: Mapped[Optional[str]] = mapped_column(String)
    value: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    utilization: Mapped[Optional[str]] = mapped_column(String)
 
 
class DeviceCompliance(Base, AuditMixin):
    __tablename__ = "device_compliance"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    device_id: Mapped[str] = mapped_column(ForeignKey("device.id", ondelete="CASCADE"), nullable=False)
    disk_enc_logs_url: Mapped[Optional[str]] = mapped_column(String)
    net_mon_logs_url: Mapped[Optional[str]] = mapped_column(String)
    av_test_logs_url: Mapped[Optional[str]] = mapped_column(String)
 
    device: Mapped[Device] = relationship()
 
 
class DeviceOwnership(Base, AuditMixin):
    __tablename__ = "device_ownership"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    device_id: Mapped[str] = mapped_column(ForeignKey("device.id", ondelete="CASCADE"), nullable=False)
    owner_employee_id: Mapped[str] = mapped_column(ForeignKey("employee.id", ondelete="SET NULL"), nullable=False)
    assigned_on: Mapped[Optional[Date]] = mapped_column(Date)
    revoked_on: Mapped[Optional[Date]] = mapped_column(Date)
    servicing_done: Mapped[Optional[str]] = mapped_column(String)
 
    device: Mapped[Device] = relationship()
    owner: Mapped[Optional[Employee]] = relationship(foreign_keys=[owner_employee_id])
 
 
# ---------------- Cloud ----------------
 
class Application(Base, AuditMixin):
    __tablename__ = "application"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
 
 
class CloudService(Base, AuditMixin):
    __tablename__ = "cloud_service"
    arn: Mapped[str] = mapped_column(String, primary_key=True)  # natural key
    provider: Mapped[Optional[str]] = mapped_column(String)
    name: Mapped[Optional[str]] = mapped_column(String)
    user_given_name: Mapped[Optional[str]] = mapped_column(String)
    resource_group: Mapped[Optional[str]] = mapped_column(String)
    tags: Mapped[Optional[str]] = mapped_column(Text)  # could be JSON
    created_on_svc: Mapped[Optional[Date]] = mapped_column("created_on_svc", Date)
    created_by_svc: Mapped[Optional[str]] = mapped_column("created_by_svc", String)
    region: Mapped[Optional[str]] = mapped_column(String)
    backup_policy: Mapped[Optional[str]] = mapped_column(String)
    autoscaling: Mapped[Optional[str]] = mapped_column(String)
    compliance: Mapped[Optional[str]] = mapped_column(String)
 
 
class CloudOptimization(Base, AuditMixin):
    __tablename__ = "cloud_optimization"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    arn: Mapped[str] = mapped_column(ForeignKey("cloud_service.arn", ondelete="CASCADE"))
    approach: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[Optional[str]] = mapped_column(String)
 
    service: Mapped[CloudService] = relationship()
 
 
class CloudBackup(Base, AuditMixin):
    __tablename__ = "cloud_backup"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    arn: Mapped[str] = mapped_column(ForeignKey("cloud_service.arn", ondelete="CASCADE"))
    backup_time: Mapped[Optional[DateTime]] = mapped_column(DateTime)
    storage_url: Mapped[Optional[str]] = mapped_column(String)
 
    service: Mapped[CloudService] = relationship()
 
 
class CloudUsage(Base, AuditMixin):
    __tablename__ = "cloud_usage"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    arn: Mapped[str] = mapped_column(ForeignKey("cloud_service.arn", ondelete="CASCADE"))
    application_id: Mapped[Optional[str]] = mapped_column(ForeignKey("application.id", ondelete="SET NULL"))
    application_name: Mapped[Optional[str]] = mapped_column(String)
    metric: Mapped[str] = mapped_column(String, nullable=False)
    metric_value: Mapped[Optional[str]] = mapped_column(String)
    observed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime)
 
    service: Mapped[CloudService] = relationship()
    application: Mapped[Optional[Application]] = relationship()
 
 
class CloudUsageDaily(Base, AuditMixin):
    __tablename__ = "cloud_usage_daily"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    arn: Mapped[str] = mapped_column(ForeignKey("cloud_service.arn", ondelete="CASCADE"))
    day: Mapped[Date] = mapped_column(Date, nullable=False)
    metric: Mapped[str] = mapped_column(String, nullable=False)
    value: Mapped[Optional[str]] = mapped_column(String)
 
    __table_args__ = (UniqueConstraint("arn", "day", "metric", name="uq_cloud_usage_daily"),)
 
    service: Mapped[CloudService] = relationship()
 
 
class CloudAlert(Base, AuditMixin):
    __tablename__ = "cloud_alert"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    arn: Mapped[str] = mapped_column(ForeignKey("cloud_service.arn", ondelete="CASCADE"))
    incident_time: Mapped[Optional[DateTime]] = mapped_column(DateTime)
    downtime: Mapped[Optional[str]] = mapped_column(String)
    incident_name: Mapped[Optional[str]] = mapped_column(String)
    incident_comment: Mapped[Optional[str]] = mapped_column(Text)
    criticality: Mapped[Optional[str]] = mapped_column(String)
    resolution_status: Mapped[Optional[str]] = mapped_column(String)
 
    service: Mapped[CloudService] = relationship()
 
 
class CloudBilling(Base, AuditMixin):
    __tablename__ = "cloud_billing"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    arn: Mapped[str] = mapped_column(ForeignKey("cloud_service.arn", ondelete="CASCADE"))
    cloud: Mapped[Optional[str]] = mapped_column(String)
    day: Mapped[Optional[Date]] = mapped_column(Date)
    daily_bill: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    billing_units: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    billing_units_unit: Mapped[Optional[str]] = mapped_column(String)
    per_unit_cost: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    total_cost: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    credits_deducted: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
 
    service: Mapped[CloudService] = relationship()
 
 
# ---------------- Paid Tools / Licenses ----------------
 
class SoftwareService(Base, AuditMixin):
    __tablename__ = "software_service"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    service_name: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String)
    provider: Mapped[Optional[str]] = mapped_column(String)
    license_type: Mapped[Optional[str]] = mapped_column(String)
    assigned_licenses: Mapped[Optional[int]] = mapped_column(Integer)
    renewal_date: Mapped[Optional[Date]] = mapped_column(Date)
 
 
class SoftwareCostMonthly(Base, AuditMixin):
    __tablename__ = "software_cost_monthly"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    service_id: Mapped[str] = mapped_column(ForeignKey("software_service.id", ondelete="CASCADE"), nullable=False)
    month: Mapped[Date] = mapped_column(Date, nullable=False)
    billing_units: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    billing_units_unit: Mapped[Optional[str]] = mapped_column(String)
    per_unit_cost: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    total_cost: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    credits_deducted: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
 
    __table_args__ = (UniqueConstraint("service_id", "month", name="uq_soft_cost_month"),)
 
    service: Mapped[SoftwareService] = relationship()
 
 
class SoftwareUsage(Base, AuditMixin):
    __tablename__ = "software_usage"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    service_id: Mapped[str] = mapped_column(ForeignKey("software_service.id", ondelete="CASCADE"), nullable=False)
    date: Mapped[Date] = mapped_column(Date, nullable=False)
    metric: Mapped[str] = mapped_column(String, nullable=False)
    value: Mapped[Optional[str]] = mapped_column(String)
    criticality: Mapped[Optional[str]] = mapped_column(String)
    compliance_status: Mapped[Optional[str]] = mapped_column(String)
 
    __table_args__ = (UniqueConstraint("service_id", "date", "metric", name="uq_software_usage"),)
 
    service: Mapped[SoftwareService] = relationship()
 
 
# ---------------- Products / Roadmap / Sprints ----------------
 
class Product(Base, AuditMixin):
    __tablename__ = "product"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
 
 
class Feature(Base, AuditMixin):
    __tablename__ = "feature"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    product_id: Mapped[str] = mapped_column(ForeignKey("product.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
 
    product: Mapped[Product] = relationship()
 
 
class Sprint(Base, AuditMixin):
    __tablename__ = "sprint"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    start_date: Mapped[Optional[Date]] = mapped_column(Date)
    end_date: Mapped[Optional[Date]] = mapped_column(Date)
    tracker_url: Mapped[Optional[str]] = mapped_column(String)
    product_id: Mapped[Optional[str]] = mapped_column(ForeignKey("product.id", ondelete="SET NULL"))
    version: Mapped[Optional[str]] = mapped_column(String)
    backlog: Mapped[Optional[str]] = mapped_column(Text)
    top_contributor_employee_id: Mapped[Optional[str]] = mapped_column(ForeignKey("employee.id", ondelete="SET NULL"))
    unknown_unknowns: Mapped[Optional[str]] = mapped_column(Text)
    completion_pct: Mapped[Optional[Numeric]] = mapped_column(Numeric(5, 2))
 
    product: Mapped[Optional[Product]] = relationship()
    top_contributor: Mapped[Optional[Employee]] = relationship(foreign_keys=[top_contributor_employee_id])
 
 
class ProductRoadmap(Base, AuditMixin):
    __tablename__ = "product_roadmap"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    quarter: Mapped[Optional[str]] = mapped_column(String)
    product_id: Mapped[str] = mapped_column(ForeignKey("product.id", ondelete="CASCADE"), nullable=False)
    functionality: Mapped[Optional[str]] = mapped_column(String)
    description: Mapped[Optional[str]] = mapped_column(Text)
    source: Mapped[Optional[str]] = mapped_column(String)
    sprints: Mapped[Optional[str]] = mapped_column(String)
    cost: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    people_assigned: Mapped[Optional[str]] = mapped_column(Text)
    impact_level: Mapped[Optional[str]] = mapped_column(String)
    impact_desc: Mapped[Optional[str]] = mapped_column(Text)
 
    product: Mapped[Product] = relationship()
 
 
class ProductRoadmapMetric(Base, AuditMixin):
    __tablename__ = "product_roadmap_metric"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    roadmap_id: Mapped[str] = mapped_column(ForeignKey("product_roadmap.id", ondelete="CASCADE"), nullable=False)
    kpi: Mapped[Optional[str]] = mapped_column(String)
    kpi_value: Mapped[Optional[str]] = mapped_column(String)
    sla: Mapped[Optional[str]] = mapped_column(String)
    sla_value: Mapped[Optional[str]] = mapped_column(String)
 
    roadmap: Mapped[ProductRoadmap] = relationship()
 
 
class Documentation(Base, AuditMixin):
    __tablename__ = "documentation"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    function: Mapped[Optional[str]] = mapped_column(String)
    title: Mapped[Optional[str]] = mapped_column(String)
    source: Mapped[Optional[str]] = mapped_column(String)
    source_type: Mapped[Optional[str]] = mapped_column(String)
    version: Mapped[Optional[str]] = mapped_column(String)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    url: Mapped[Optional[str]] = mapped_column(String)
    product_id: Mapped[Optional[str]] = mapped_column(ForeignKey("product.id", ondelete="SET NULL"))
 
    product: Mapped[Optional[Product]] = relationship()
 
 
class ComplianceAudit(Base, AuditMixin):
    __tablename__ = "compliance_audit"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    audit_cycle: Mapped[Optional[str]] = mapped_column(String)
    due_date: Mapped[Optional[Date]] = mapped_column(Date)
    task_title: Mapped[Optional[str]] = mapped_column(String)
    requirement: Mapped[Optional[str]] = mapped_column(Text)
    task_description: Mapped[Optional[str]] = mapped_column(Text)
    task_status: Mapped[Optional[str]] = mapped_column(String)
    review_status: Mapped[Optional[str]] = mapped_column(String)
    screenshot_urls: Mapped[Optional[str]] = mapped_column(Text)
    evidence_urls: Mapped[Optional[str]] = mapped_column(Text)
    pdf_urls: Mapped[Optional[str]] = mapped_column(Text)
 
 
class RndIdea(Base, AuditMixin):
    __tablename__ = "rnd_idea"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    product_name: Mapped[Optional[str]] = mapped_column(String)
    feature: Mapped[Optional[str]] = mapped_column(String)
    title: Mapped[Optional[str]] = mapped_column(String)
    description: Mapped[Optional[str]] = mapped_column(Text)
    source: Mapped[Optional[str]] = mapped_column(String)
    budget: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    difficulty: Mapped[Optional[str]] = mapped_column(String)
    urgency: Mapped[Optional[str]] = mapped_column(String)
 
 
# ---------------- Deployments ----------------
 
class Organization(Base, AuditMixin):
    __tablename__ = "organization"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[Optional[str]] = mapped_column(String)  # Customer|Vendor|Internal
 
 
class Deployment(Base, AuditMixin):
    __tablename__ = "deployment"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    type: Mapped[Optional[str]] = mapped_column(String)    # Customer|Internal
    status: Mapped[Optional[str]] = mapped_column(String)  # New|Existing
    customer_org_id: Mapped[Optional[str]] = mapped_column(ForeignKey("organization.id", ondelete="SET NULL"))
    vendor_org_id: Mapped[Optional[str]] = mapped_column(ForeignKey("organization.id", ondelete="SET NULL"))
    project_or_product: Mapped[Optional[str]] = mapped_column(String)
    statement_of_work: Mapped[Optional[str]] = mapped_column(Text)
    start_of_work: Mapped[Optional[Date]] = mapped_column(Date)
    go_live_date: Mapped[Optional[Date]] = mapped_column(Date)
    business_user_spoc: Mapped[Optional[str]] = mapped_column(String)
    business_it_spoc: Mapped[Optional[str]] = mapped_column(String)
    vendor_spoc: Mapped[Optional[str]] = mapped_column(String)
    revenue: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 2))
    contract_doc_id: Mapped[Optional[str]] = mapped_column(String)
    utilization_summary: Mapped[Optional[str]] = mapped_column(Text)
    vapt_doc_id: Mapped[Optional[str]] = mapped_column(String)
    roi_summary: Mapped[Optional[str]] = mapped_column(Text)
    deployment_category: Mapped[Optional[str]] = mapped_column(String)
 
    __table_args__ = (CheckConstraint("go_live_date IS NULL OR start_of_work IS NULL OR go_live_date >= start_of_work", name="ck_go_live_ge_start"),)
 
    customer_org: Mapped[Optional[Organization]] = relationship(foreign_keys=[customer_org_id])
    vendor_org: Mapped[Optional[Organization]] = relationship(foreign_keys=[vendor_org_id])
 
 
class DeploymentSla(Base, AuditMixin):
    __tablename__ = "deployment_sla"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    metric_name: Mapped[Optional[str]] = mapped_column(String)
    metric_value: Mapped[Optional[str]] = mapped_column(String)
 
    deployment: Mapped[Deployment] = relationship()
 
 
class DeploymentSlaCompliance(Base, AuditMixin):
    __tablename__ = "deployment_sla_compliance"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    sla_id: Mapped[str] = mapped_column(ForeignKey("deployment_sla.id", ondelete="CASCADE"), nullable=False)
    tested_on: Mapped[Optional[Date]] = mapped_column(Date)
    status: Mapped[Optional[str]] = mapped_column(String)
    comments: Mapped[Optional[str]] = mapped_column(Text)
    artifact_urls: Mapped[Optional[str]] = mapped_column(Text)
 
    sla: Mapped[DeploymentSla] = relationship()
 
 
class DeploymentBlocker(Base, AuditMixin):
    __tablename__ = "deployment_blocker"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    funnel_step_id: Mapped[Optional[str]] = mapped_column(ForeignKey("funnel_step.id", ondelete="SET NULL"))
    blocked_by: Mapped[Optional[str]] = mapped_column(String)
    details: Mapped[Optional[str]] = mapped_column(Text)
    blocked_since: Mapped[Optional[Date]] = mapped_column(Date)
 
    deployment: Mapped[Deployment] = relationship()
    funnel_step: Mapped[Optional[FunnelStep]] = relationship()
 
 
class DeploymentFeedback(Base, AuditMixin):
    __tablename__ = "deployment_feedback"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    person_name: Mapped[Optional[str]] = mapped_column(String)
    designation: Mapped[Optional[str]] = mapped_column(String)
    company_name: Mapped[Optional[str]] = mapped_column(String)
    product_name: Mapped[Optional[str]] = mapped_column(String)
    live_since: Mapped[Optional[Date]] = mapped_column(Date)
    rating: Mapped[Optional[Numeric]] = mapped_column(Numeric(3, 2))
    comments: Mapped[Optional[str]] = mapped_column(Text)
    source: Mapped[Optional[str]] = mapped_column(String)
 
    deployment: Mapped[Deployment] = relationship()
 
 
class DeploymentComm(Base, AuditMixin):
    __tablename__ = "deployment_comm"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    date: Mapped[Optional[Date]] = mapped_column(Date)
    thread_id: Mapped[Optional[str]] = mapped_column(String)
    message: Mapped[Optional[str]] = mapped_column(Text)
    sender_name: Mapped[Optional[str]] = mapped_column(String)
    sender_username: Mapped[Optional[str]] = mapped_column(String)
    sender_role: Mapped[Optional[str]] = mapped_column(String)
    is_vendor: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_customer: Mapped[Optional[bool]] = mapped_column(Boolean)
    cc_usernames: Mapped[Optional[str]] = mapped_column(Text)
    type: Mapped[Optional[str]] = mapped_column(String)  # Feedback|Bug|Downtime|Upgrades|Patching|Maintenance
 
    deployment: Mapped[Deployment] = relationship()
 
 
class DeploymentSprintMap(Base, AuditMixin):
    __tablename__ = "deployment_sprint_map"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    sprint_id: Mapped[str] = mapped_column(ForeignKey("sprint.id", ondelete="CASCADE"), nullable=False)
    implementation_tracker_url: Mapped[Optional[str]] = mapped_column(String)
 
    __table_args__ = (UniqueConstraint("deployment_id", "sprint_id", name="uq_deployment_sprint"),)
 
    deployment: Mapped[Deployment] = relationship()
    sprint: Mapped[Sprint] = relationship()
 
 
class DeploymentCost(Base, AuditMixin):
    __tablename__ = "deployment_cost"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    cost_id: Mapped[Optional[str]] = mapped_column(String)
    cost_value: Mapped[Optional[Numeric]] = mapped_column(Numeric(18, 6))
    cost_type: Mapped[Optional[str]] = mapped_column(String)        # Planned|Additional
    resource_id: Mapped[Optional[str]] = mapped_column(String)
    resource_type: Mapped[Optional[str]] = mapped_column(String)    # Personnel|Infra|License|Hardware|...
    comments: Mapped[Optional[str]] = mapped_column(Text)
    cost_nature: Mapped[Optional[str]] = mapped_column(String)      # One-time|Monthly|Weekly|...
 
    deployment: Mapped[Deployment] = relationship()
 
 
class DeploymentUtil(Base, AuditMixin):
    __tablename__ = "deployment_util"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    deployment_id: Mapped[str] = mapped_column(ForeignKey("deployment.id", ondelete="CASCADE"), nullable=False)
    day: Mapped[Optional[Date]] = mapped_column(Date)
    user_id: Mapped[Optional[str]] = mapped_column(String)
    product: Mapped[Optional[str]] = mapped_column(String)
    feature: Mapped[Optional[str]] = mapped_column(String)
    log_json: Mapped[Optional[str]] = mapped_column(Text)
 
    deployment: Mapped[Deployment] = relationship()
 
 
# ---------------- Agent ----------------
 
class McpServer(Base, AuditMixin):
    __tablename__ = "mcp_server"
    url: Mapped[str] = mapped_column(String, primary_key=True)  # natural key
    purpose: Mapped[Optional[str]] = mapped_column(String)
 
 
class AiAgentTask(Base, AuditMixin):
    __tablename__ = "ai_agent_task"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    task_type: Mapped[Optional[str]] = mapped_column(String)
    frequency: Mapped[Optional[str]] = mapped_column(String)
    initial_instructions: Mapped[Optional[str]] = mapped_column(Text)
    contexts_used: Mapped[Optional[str]] = mapped_column(Text)
    final_output: Mapped[Optional[str]] = mapped_column(Text)
    user_review: Mapped[Optional[str]] = mapped_column(Text)
 
 
# ---------------- Engine / Session ----------------
 
# Prefer Supabase Postgres URL if provided; otherwise fall back to a local SQLite DB for dev.
_database_url: str = (
    os.getenv("DATABASE_URL")
    or os.getenv("SUPABASE_DB_URL")
    or os.getenv("SUPABASE_POSTGRES_URL")
    or os.getenv("SUPABASE_DATABASE_URL")
    or "sqlite:///./app.db"
)
print(f"Database URL: {_database_url}")
_is_sqlite: bool = _database_url.startswith("sqlite:")
 
if _is_sqlite:
    engine = create_engine(_database_url, connect_args={"check_same_thread": False}, pool_pre_ping=True)
else:
    engine = create_engine(_database_url, pool_pre_ping=True)
 
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
 
 
def get_db() -> Generator[Session, None, None]:
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
 