# Secure Lab Session Booking

BMSCE CNS AAT 1 prototype using React, FastAPI, Python TCP sockets and AES-256-GCM.

React sends an HTTP request to FastAPI through Vite's local proxy. FastAPI opens a TCP connection to the booking server. The booking request and reply are encrypted before they are written to that socket. The demo uses loopback addresses and a shared key. Restarting the TCP server clears all bookings.

## Ubuntu WSL setup

Install Python 3.10+ with `venv`, OpenSSL, and Node.js 20+. Open the project folder in VS Code using the WSL extension and run these commands in Bash from the project root.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm ci)

if [ ! -e .env ]; then
    (umask 077; set -o noclobber; key=$(openssl rand -base64 32) && printf 'LAB_BOOKING_KEY=%s\n' "$key" > .env)
fi
```

Both Python services load the same key from the Git-ignored `.env` file.

### Terminal 1 — TCP booking server

```bash
source ./.env
export LAB_BOOKING_KEY
.venv/bin/python -m backend.server
```

### Terminal 2 — FastAPI

```bash
source ./.env
export LAB_BOOKING_KEY
.venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

### Terminal 3 — React

```bash
cd frontend
npm run dev
```

Open http://127.0.0.1:5173.

If Windows already uses or forwards port 5173, run `npm run dev -- --port 5174` in Terminal 3 and open http://127.0.0.1:5174.

## Windows setup

Install Python 3.10+ and Node.js 20+. Open the extracted project folder in VS Code. Run these commands in PowerShell from the project root.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) {
    $key = .\.venv\Scripts\python.exe -c "import base64, secrets; print(base64.b64encode(secrets.token_bytes(32)).decode())"
    [System.IO.File]::WriteAllText((Join-Path (Get-Location).Path '.env'), "LAB_BOOKING_KEY=$key`n")
}
```

Both Python services load the same key from the Git-ignored `.env` file.

### Terminal 1 — TCP booking server

```powershell
$env:LAB_BOOKING_KEY = (Get-Content .env -TotalCount 1).Split('=', 2)[1]
.\.venv\Scripts\python.exe -m backend.server
```

### Terminal 2 — FastAPI

```powershell
$env:LAB_BOOKING_KEY = (Get-Content .env -TotalCount 1).Split('=', 2)[1]
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

### Terminal 3 — React

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173.

## AAT demonstration

1. Open two tabs before making any booking. Select the same session in both.
2. Enter a different sample USN in each tab. Submit both bookings. One gets **Booking confirmed**, and the other gets **Slot already booked**. Use the TCP server terminal to show the decrypted requests and encrypted reply status.
3. Choose an available session, stop the TCP server with Ctrl+C, then submit to show the unavailable-server message. Restart the TCP server to reset the demo.

## How it works

- TCP provides an ordered byte stream. A four-byte length prefix marks the end of each encrypted frame even if it arrives in pieces.
- AES-GCM uses a fresh nonce for each request and reply and checks whether each encrypted payload was changed.
- A separate thread handles each TCP connection. A lock covers the availability check and booking together, so two requests cannot reserve the same session.
- The demo displays decrypted USNs in the TCP terminal for the assignment. Use sample USNs when presenting.
