from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.models import SeatStatus


class EventCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    photo_url: str | None = Field(default=None, max_length=255)
    venue: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=60)
    starts_at: AwareDatetime
    sale_opens_at: AwareDatetime
    ticket_price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)

    @model_validator(mode="after")
    def sale_opens_before_start(self):
        if self.sale_opens_at >= self.starts_at:
            raise ValueError("Ticket sales must open before the event starts.")
        return self


class EventUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    photo_url: str | None = Field(default=None, max_length=255)
    venue: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=60)
    starts_at: AwareDatetime | None = None
    sale_opens_at: AwareDatetime | None = None
    ticket_price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)

    @model_validator(mode="after")
    def sale_opens_before_start(self):
        # partial updates are re-checked in the route against stored values
        if self.starts_at and self.sale_opens_at and self.sale_opens_at >= self.starts_at:
            raise ValueError("Ticket sales must open before the event starts.")
        return self


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organizer_id: int
    name: str
    description: str | None
    photo_url: str | None
    venue: str | None
    city: str | None
    starts_at: AwareDatetime
    sale_opens_at: AwareDatetime
    ticket_price: Decimal


class SeatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    seat_number: str
    status: SeatStatus


class BulkSeatsRequest(BaseModel):
    rows: int = Field(ge=1, le=26)  # one letter per row
    seats_per_row: int = Field(ge=1, le=100)