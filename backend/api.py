import socket

from cryptography.exceptions import InvalidTag
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .protocol import ADDRESS, REPLY, REQUEST, TIMEOUT, load_cipher, receive_message, send_message

app = FastAPI(title="Lab Session Booking")
cipher = load_cipher()


class Booking(BaseModel):
    usn: str = Field(min_length=5, max_length=20, pattern=r"^[A-Za-z0-9]+$")
    slot: str = Field(min_length=1, max_length=30)


def exchange(message):
    try:
        with socket.create_connection(ADDRESS, timeout=TIMEOUT) as connection:
            send_message(connection, cipher, message, REQUEST)
            return receive_message(connection, cipher, REPLY)
    except OSError as error:
        raise HTTPException(503, "TCP booking server is unavailable or timed out.") from error
    except (EOFError, ValueError, InvalidTag) as error:
        raise HTTPException(502, "TCP booking server closed the connection or sent an invalid reply.") from error


@app.get("/api/slots")
def list_slots():
    return exchange({"action": "list"})


@app.post("/api/book")
def book(booking: Booking):
    result = exchange({"action": "book", "usn": booking.usn.upper(), "slot": booking.slot})
    if result["status"] == "conflict":
        raise HTTPException(409, result["message"])
    if result["status"] == "invalid":
        raise HTTPException(400, result["message"])
    return result
