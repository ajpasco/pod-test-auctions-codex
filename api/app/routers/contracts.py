from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class EmailInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class SignIn(EmailInput):
    password: str = Field(min_length=1, max_length=1024)


class InviteMember(EmailInput):
    pass


class TokenInput(BaseModel):
    token: str = Field(min_length=1, max_length=128)


class Join(TokenInput, SignIn):
    display_name: str = Field(min_length=1, max_length=80)


class PasswordReset(TokenInput):
    password: str = Field(min_length=1, max_length=1024)


class Resource(BaseModel):
    id: UUID


class LotUpdate(BaseModel):
    current_price_cents: int
    bid_count: int
    ends_at: datetime


class PublicLot(Resource, LotUpdate):
    lot_number: int
    title: str
    category: str
    location: str
    status: str


class ListingDraft(BaseModel):
    title: str = Field(max_length=120)
    description: str
    category: str = Field(max_length=80)
    location: str = Field(max_length=120)
    condition: str = Field(max_length=80)
    start_price_cents: int = Field(ge=0)
    starts_at: datetime | None = None
    duration_seconds: int | None = None


class PhotoUpload(BaseModel):
    content_type: str = Field(max_length=120)
    size_bytes: int = Field(gt=0)


class PhotoUploadTarget(BaseModel):
    photo_id: UUID
    url: str


class BidSubmission(BaseModel):
    maximum_cents: int = Field(strict=True)
    reviewed_minimum_cents: int | None = None
    reviewed_edit_id: UUID | None = None
    client_token: UUID


class PrivateBid(LotUpdate):
    auction_id: UUID
    maximum_cents: int
    position: str
    receipt_code: str
    extended: bool


class Preferences(BaseModel):
    outbid: bool
    ending_soon: bool
    lost: bool
    unsold: bool
    payment_received: bool
    unpaid: bool


class ReceiptMatch(BaseModel):
    auction_id: UUID
    status: str
    sequence: int


class PublicEvidence(BaseModel):
    status: Literal["cancelled"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    auction_id: UUID
    fingerprint: str
    entries: list[dict[str, object]]


class Publication(BaseModel):
    status: str
    url: str | None


class AccountModeration(BaseModel):
    revision: int = Field(ge=0, strict=True)
    suspended: bool


class Removal(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class AuditAction(Resource):
    action: str
    occurred_at: datetime


class PrivateOrder(Resource):
    auction_id: UUID
    final_price_cents: int
    status: str
    due_at: datetime


class CheckoutLink(BaseModel):
    url: str


class Rating(BaseModel):
    stars: int = Field(strict=True, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)


class PublicProfile(Resource):
    display_name: str
    rating_count: int
    rating_average: float | None = None
    comments: list[str] | None = None
    unpaid_count: int


class DeletionStatus(BaseModel):
    state: Literal["active", "pending", "deleted"]
    obligations: list[str]
