from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

app = FastAPI()

class DeskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"

class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"

class DeskCreate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(gt=0)
    status: DeskStatus

class DeskUpdate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(gt=0)
    status: DeskStatus

class Desk(DeskCreate):
    id: int

class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: str
    payment_status: PaymentStatus

class Booking(BookingCreate):
    id: int

desks: List[dict] = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]

bookings: List[dict] = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]


def get_desk_or_404(desk_id: int):
    for d in desks:
        if d["id"] == desk_id:
            return d
    raise HTTPException(status_code=404, detail="Desk not found")


@app.post("/desks", response_model=Desk, status_code=201)
def create_desk(payload: DeskCreate):
    for d in desks:
        if d["desk_number"] == payload.desk_number:
            raise HTTPException(status_code=400, detail="Desk number already exists")
    new_id = max([d["id"] for d in desks], default=0) + 1
    new_desk = {"id": new_id, **payload.dict()}
    desks.append(new_desk)
    return new_desk


@app.get("/desks", response_model=List[Desk])
def list_desks(
    zone_keyword: Optional[str] = None,
    max_price: Optional[float] = None,
    status: Optional[DeskStatus] = None
):
    result = desks
    if zone_keyword:
        kw = zone_keyword.lower()
        result = [d for d in result if kw in d["zone"].lower()]
    if max_price is not None:
        result = [d for d in result if d["price_per_day"] <= max_price]
    if status:
        result = [d for d in result if d["status"] == status]
    return result


@app.get("/desks/{desk_id}", response_model=Desk)
def get_desk(desk_id: int):
    return get_desk_or_404(desk_id)


@app.put("/desks/{desk_id}", response_model=Desk)
def update_desk(desk_id: int, payload: DeskUpdate):
    desk = get_desk_or_404(desk_id)
    for d in desks:
        if d["desk_number"] == payload.desk_number and d["id"] != desk_id:
            raise HTTPException(status_code=400, detail="Desk number already exists")
    desk.update(payload.dict())
    return desk


@app.delete("/desks/{desk_id}", status_code=204)
def delete_desk(desk_id: int):
    desk = get_desk_or_404(desk_id)
    desks.remove(desk)
    return None


@app.post("/bookings", response_model=Booking, status_code=201)
def create_booking(payload: BookingCreate):
    desk = None
    for d in desks:
        if d["id"] == payload.desk_id:
            desk = d
            break
    if desk is None:
        raise HTTPException(status_code=400, detail="Desk not found")
    if desk["status"] != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Desk is not available")
    if any(b["desk_id"] == payload.desk_id and b["booking_date"] == payload.booking_date for b in bookings):
        raise HTTPException(status_code=400, detail="This desk is already booked for the given date")
    new_id = max([b["id"] for b in bookings], default=0) + 1
    new_booking = {"id": new_id, **payload.dict()}
    bookings.append(new_booking)
    return new_booking


@app.get("/bookings", response_model=List[Booking])
def list_bookings():
    return bookings