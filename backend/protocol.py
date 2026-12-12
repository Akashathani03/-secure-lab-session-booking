import base64
import json
import os
import struct

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ADDRESS = ("127.0.0.1", 5050)
TIMEOUT = 5
MAX_FRAME = 8192
REQUEST = b"lab-booking/request"
REPLY = b"lab-booking/reply"


def load_cipher():
    key = base64.b64decode(os.environ["LAB_BOOKING_KEY"], validate=True)
    if len(key) != 32:
        raise ValueError("LAB_BOOKING_KEY must encode 32 bytes")
    return AESGCM(key)


def read_exact(connection, length):
    data = bytearray()
    while len(data) < length:
        chunk = connection.recv(length - len(data))
        if not chunk:
            raise EOFError("Connection closed before the frame arrived")
        data.extend(chunk)
    return bytes(data)


def send_message(connection, cipher, message, direction):
    nonce = os.urandom(12)
    plaintext = json.dumps(message).encode("utf-8")
    frame = nonce + cipher.encrypt(nonce, plaintext, direction)
    if len(frame) > MAX_FRAME:
        raise ValueError("Message is too large")
    connection.sendall(struct.pack("!I", len(frame)) + frame)


def receive_message(connection, cipher, direction):
    length = struct.unpack("!I", read_exact(connection, 4))[0]
    if not 28 <= length <= MAX_FRAME:
        raise ValueError("Invalid frame size")
    frame = read_exact(connection, length)
    plaintext = cipher.decrypt(frame[:12], frame[12:], direction)
    message = json.loads(plaintext)
    if not isinstance(message, dict):
        raise ValueError("Expected a JSON object")
    return message
