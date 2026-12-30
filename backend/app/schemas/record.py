from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    database: str
    timestamp: datetime


class RecordCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    department: str = Field(..., min_length=2, max_length=150)
    category: str = Field(..., min_length=2, max_length=100)
    issued_by: str = Field(..., min_length=2, max_length=150)
    recipient_name: Optional[str] = Field(default=None, max_length=150)
    summary: str = Field(..., min_length=5, max_length=5000)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    record_action: Literal["ISSUED", "AMENDED", "REVOKED"] = "ISSUED"
    parent_record_number: Optional[str] = Field(default=None, max_length=64)
    claimed_issue_date: Optional[date] = None


class RecordResponse(BaseModel):
    id: str
    record_number: str
    log_index: int
    title: str
    department: str
    category: str
    issued_by: str
    recipient_name: Optional[str]
    summary: str
    metadata: Dict[str, Any]
    document_hash: str
    previous_hash: str
    merkle_root_at_issue: str
    signature_hex: str
    public_key_hex: str
    signing_key_id: str = "auth-ed25519-v1"
    record_action: str
    version: int
    parent_record_number: Optional[str]
    claimed_issue_date: Optional[date] = None
    holder_token: Optional[str] = None
    qr_verification_url: Optional[str] = None
    status: str
    created_at: datetime


class PublicRecordResponse(BaseModel):
    """Privacy-preserving public representation with personal recipient details redacted."""

    id: str
    record_number: str
    log_index: int
    title: str
    department: str
    category: str
    issued_by: str
    recipient_name: Optional[str] = None
    recipient_redacted: bool = True
    summary: str
    metadata: Dict[str, Any]
    document_hash: str
    previous_hash: str
    merkle_root_at_issue: str
    signature_hex: str
    public_key_hex: str
    signing_key_id: str = "auth-ed25519-v1"
    record_action: str
    version: int
    parent_record_number: Optional[str]
    claimed_issue_date: Optional[date] = None
    status: str
    created_at: datetime


class MerkleProofStep(BaseModel):
    hash: str
    position: Literal["left", "right"]


class VerifyRequest(BaseModel):
    record_number: Optional[str] = None
    document_hash: Optional[str] = None


class VerifyResponse(BaseModel):
    verified: bool
    verification_status: Literal["VALID", "INVALID", "UNABLE_TO_VERIFY"] = "INVALID"
    is_revoked: bool = False
    witness_verified: bool = False
    witness_checkpoint_seq: Optional[int] = None
    witness_tree_size: Optional[int] = None
    witness_accepted_at: Optional[str] = None
    reason: str
    integrity_disclaimer: str
    record: Optional[PublicRecordResponse] = None
    superseded_by: Optional[str] = None
    latest_version_action: Optional[str] = None
    current_merkle_root: str
    signature_valid: bool
    merkle_inclusion_valid: bool
    chain_link_valid: bool
    date_verification_status: Optional[str] = None
    date_discrepancy_days: Optional[int] = None
    date_timestamp_source: Optional[str] = None
    merkle_proof: List[MerkleProofStep] = Field(default_factory=list)


class IntegrityAlert(BaseModel):
    severity: Literal["HIGH", "MEDIUM", "INFO"]
    alert_type: str
    record_number: Optional[str] = None
    log_index: Optional[int] = None
    claimed_issue_date: Optional[str] = None
    trusted_log_date: Optional[str] = None
    timestamp_source: Optional[str] = None
    discrepancy_days: Optional[int] = None
    message: str


class AuditEventResponse(BaseModel):
    id: str
    event_type: str
    record_id: Optional[str]
    record_number: Optional[str]
    actor: str
    details: str
    merkle_root: Optional[str]
    created_at: datetime


class CheckpointResponse(BaseModel):
    log_id: str
    checkpoint_seq: int
    tree_size: int
    merkle_root: str
    timestamp: str
    checkpoint_hash: str
    signature_hex: str
    public_key_hex: str
    signing_key_id: str = "auth-ed25519-v1"


class WitnessCheckpointResponse(BaseModel):
    log_id: str
    checkpoint_seq: int
    tree_size: int
    merkle_root: str
    timestamp: str
    checkpoint_hash: str
    consistency_mode: str
    accepted_at: str
    receipt_hash: Optional[str] = None
    witness_signature_hex: Optional[str] = None
    witness_public_key_hex: Optional[str] = None
    witness_key_fingerprint: Optional[str] = None


class WitnessAlertResponse(BaseModel):
    severity: str
    alert_type: str
    message: str
    checkpoint_seq: Optional[int] = None
    tree_size: Optional[int] = None
    created_at: str


class DeliveryQueueItemResponse(BaseModel):
    id: str
    checkpoint_seq: int
    tree_size: int
    merkle_root: str
    delivery_status: str
    attempt_count: int
    max_attempts: int
    next_retry_at: Optional[datetime] = None
    last_attempt_at: Optional[datetime] = None
    witnessed_at: Optional[datetime] = None
    last_error: Optional[str] = None
    created_at: datetime


class AuditSummaryResponse(BaseModel):
    total_records: int
    total_departments: int
    current_merkle_root: str
    latest_record_number: Optional[str]
    public_key_hex: str
    authority_key_fingerprint: str
    witness_key_fingerprint: Optional[str] = None
    witness_base_url: str
    witness_receipt_verified: Optional[bool] = None
    integrity_status: Literal["HEALTHY", "COMPROMISED"]
    witness_status: str
    witness_health: str
    witness_last_verified_at: Optional[str] = None
    pending_queue_count: int = 0
    failed_queue_count: int = 0
    last_successful_delivery_at: Optional[datetime] = None
    latest_authority_checkpoint: Optional[CheckpointResponse] = None
    latest_witnessed_checkpoint: Optional[WitnessCheckpointResponse] = None
    delivery_queue: List[DeliveryQueueItemResponse] = Field(default_factory=list)
    witness_alerts: List[WitnessAlertResponse] = Field(default_factory=list)
    integrity_alerts: List[IntegrityAlert] = Field(default_factory=list)
    recent_events: List[AuditEventResponse]


class ProofBundleCanonicalPayload(BaseModel):
    record_number: str
    log_index: int
    title: str
    department: str
    category: str
    issued_by: str
    recipient_name: str
    summary: str
    metadata: Dict[str, Any]
    previous_hash: str
    record_action: str
    version: int
    parent_record_number: str
    commitment_salt: str = ""
    claimed_issue_date: Optional[str] = None


class ProofBundleResponse(BaseModel):
    bundle_version: Literal["1.0"] = "1.0"
    algorithm: str = "SHA256-CANONICAL-JSON-V1 / Ed25519 / RFC9162-MERKLE-SHA256"
    merkle_algorithm: Literal["RFC9162_SHA256"] = "RFC9162_SHA256"
    log_id: str
    record_id: str
    record_number: str
    log_index: int
    version: int
    tree_size: int
    canonical_payload: ProofBundleCanonicalPayload
    document_hash: str = Field(..., min_length=64, max_length=64)
    signature_hex: str = Field(..., min_length=128, max_length=128)
    public_key_hex: str = Field(..., min_length=64, max_length=64)
    key_id: str
    authority_key_fingerprint: str
    merkle_proof: List[MerkleProofStep] = Field(default_factory=list)
    checkpoint: Optional[CheckpointResponse] = None
    witness_receipt: Optional[WitnessCheckpointResponse] = None
    exported_at: str
    offline_limitations: str
    privacy_notice: str = (
        "canonical_payload reproduces the exact fields committed into document_hash so offline "
        "WebCrypto verification remains valid. SHA-256 commitment is not anonymization; avoid "
        "anchoring unnecessary personal data in new records."
    )
