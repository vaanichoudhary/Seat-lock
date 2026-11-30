import hashlib
import hmac
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.bookings import get_own_booking
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.models import (
    Booking, BookingStatus, IdempotencyKey, OutboxEvent, Payment, PaymentStatus, User,
)
from app.schemas.bookings import MockGatewayRequest, PaymentOut, WebhookRequest, WebhookResponse
from app.services.bookings import confirm_booking, release_booking

router = APIRouter(tags=["payments"])


def _replay(saved: IdempotencyKey, request_hash: str) -> JSONResponse:
    """Answer a repeated request with the response we already sent the first time."""
    if saved.request_hash != request_hash:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "This Idempotency-Key was already used for a different request",
        )
    return JSONResponse(status_code=saved.response_status, content=saved.response_body)


async def _find_key(db: AsyncSession, user: User, key: str) -> IdempotencyKey | None:
    result = await db.execute(
        select(IdempotencyKey).where(IdempotencyKey.user_id == user.id, IdempotencyKey.key == key)
    )
    return result.scalar_one_or_none()


@router.post("/bookings/{booking_id}/pay", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def pay_for_booking(
    booking_id: int,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # a reused key must always describe the same request
    request_hash = hashlib.sha256(f"pay:{booking_id}".encode()).hexdigest()

    # lock the booking so concurrent pay requests for it are serialized
    booking = await get_own_booking(db, booking_id, user, lock=True)

    saved = await _find_key(db, user, idempotency_key)
    if saved is not None:
        return _replay(saved, request_hash)

    if booking.status != BookingStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This booking is {booking.status.value} and can no longer be paid for.")
    if booking.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_409_CONFLICT, "This booking has expired. Please select your seats again.")

    # a new key for a booking that already has a live payment is still a double charge
    open_payment = await db.execute(
        select(Payment.id).where(
            Payment.booking_id == booking.id,
            Payment.status.in_([PaymentStatus.PENDING, PaymentStatus.SUCCEEDED]),
        )
    )
    if open_payment.first() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This booking already has a payment in progress")

    # a real gateway (Stripe, Razorpay) would be called here and return this reference
    payment = Payment(
        booking_id=booking.id,
        amount=booking.total_amount,
        status=PaymentStatus.PENDING,
        gateway_ref=f"mock_{uuid.uuid4().hex}",
    )
    db.add(payment)
    await db.flush()

    body = jsonable_encoder(PaymentOut.model_validate(payment))
    # stored in the same transaction as the payment, so they commit together
    db.add(IdempotencyKey(
        user_id=user.id, key=idempotency_key, request_hash=request_hash,
        response_status=status.HTTP_201_CREATED, response_body=body,
    ))
    try:
        await db.commit()
    except IntegrityError:  # uq_idem_user_key: a concurrent identical request won the race
        await db.rollback()
        saved = await _find_key(db, user, idempotency_key)
        if saved is None:
            raise
        return _replay(saved, request_hash)

    return JSONResponse(status_code=status.HTTP_201_CREATED, content=body)


@router.post("/payments/webhook", response_model=WebhookResponse)
async def payment_webhook(
    body: WebhookRequest,
    webhook_secret: str = Header(alias="X-Webhook-Secret"),
    db: AsyncSession = Depends(get_db),
):
    """Called by the payment gateway when a payment finishes."""
    # constant-time comparison prevents timing attacks on the secret
    if not hmac.compare_digest(webhook_secret, settings.payment_webhook_secret):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook secret")
    return await _apply_gateway_result(db, body.gateway_ref, body.status)


@router.post("/payments/mock/{gateway_ref}/complete", response_model=WebhookResponse)
async def mock_gateway_complete(
    gateway_ref: str,
    body: MockGatewayRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Demo stand-in for a hosted payment page.

    The browser can't call the webhook (it would expose the secret), so the
    buyer picks the outcome here and the same webhook logic runs.
    """
    if not settings.mock_gateway_enabled:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    owner_id = await db.scalar(
        select(Booking.user_id).join(Payment, Payment.booking_id == Booking.id)
        .where(Payment.gateway_ref == gateway_ref)
    )
    if owner_id != user.id:  # also covers an unknown reference
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown payment")
    return await _apply_gateway_result(db, gateway_ref, body.status)


async def _apply_gateway_result(db: AsyncSession, gateway_ref: str, outcome: str) -> WebhookResponse:
    result = await db.execute(
        select(Payment).where(Payment.gateway_ref == gateway_ref).with_for_update()
    )
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown payment")

    booking = (
        await db.execute(select(Booking).where(Booking.id == payment.booking_id).with_for_update())
    ).scalar_one()

    # gateways retry webhooks: an already-processed payment just reports its result
    if payment.status != PaymentStatus.PENDING:
        return WebhookResponse(payment_status=payment.status, booking_status=booking.status)

    if outcome == "failed":
        payment.status = PaymentStatus.FAILED
        if booking.status == BookingStatus.PENDING:
            await release_booking(db, booking, BookingStatus.FAILED)
    else:
        payment.status = PaymentStatus.SUCCEEDED
        if booking.status == BookingStatus.PENDING and booking.expires_at > datetime.now(timezone.utc):
            await confirm_booking(db, booking)
            # transactional outbox: the email is queued atomically with the confirmation
            db.add(OutboxEvent(
                event_type="booking.confirmed",
                payload={"booking_id": booking.id, "user_id": booking.user_id},
            ))
        else:
            # paid too late (booking cancelled or expired): queue a refund
            if booking.status == BookingStatus.PENDING:
                await release_booking(db, booking, BookingStatus.EXPIRED)
            db.add(OutboxEvent(
                event_type="payment.refund_required",
                payload={"payment_id": payment.id, "booking_id": booking.id, "amount": str(payment.amount)},
            ))

    await db.commit()
    return WebhookResponse(payment_status=payment.status, booking_status=booking.status)
