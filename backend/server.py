import re
import socketserver
import threading

from cryptography.exceptions import InvalidTag

from .protocol import ADDRESS, REPLY, REQUEST, TIMEOUT, load_cipher, receive_message, send_message

SESSIONS = {
    "morning": "09:00 – 10:00",
    "midday": "11:00 – 12:00",
    "afternoon": "14:00 – 15:00",
}


class BookingServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self):
        self.cipher = load_cipher()
        self.bookings = {}
        self.booking_lock = threading.Lock()
        super().__init__(ADDRESS, BookingHandler)

    def process(self, request):
        if request.get("action") == "list":
            with self.booking_lock:
                slots = [
                    {"id": slot, "time": time, "available": slot not in self.bookings}
                    for slot, time in SESSIONS.items()
                ]
            return {"status": "ok", "slots": slots}

        slot = request.get("slot")
        usn = request.get("usn")
        if (
            request.get("action") != "book"
            or not isinstance(slot, str)
            or slot not in SESSIONS
            or not isinstance(usn, str)
            or not re.fullmatch(r"[A-Z0-9]{5,20}", usn)
        ):
            return {"status": "invalid", "message": "Enter a valid USN and select a session."}

        print(f"Decrypted booking request: USN={usn}, session={slot}", flush=True)
        with self.booking_lock:
            if slot in self.bookings:
                return {"status": "conflict", "message": "Slot already booked."}
            self.bookings[slot] = usn

        return {"status": "confirmed", "message": f"Booking confirmed for {SESSIONS[slot]}."}


class BookingHandler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(TIMEOUT)
        try:
            request = receive_message(self.request, self.server.cipher, REQUEST)
            response = self.server.process(request)
            send_message(self.request, self.server.cipher, response, REPLY)
            print(f"Encrypted reply sent: {response['status']}", flush=True)
        except (OSError, EOFError, ValueError, InvalidTag) as error:
            print(f"Connection ended: {type(error).__name__}", flush=True)


if __name__ == "__main__":
    with BookingServer() as server:
        print(f"Booking TCP server listening on {ADDRESS[0]}:{ADDRESS[1]}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
