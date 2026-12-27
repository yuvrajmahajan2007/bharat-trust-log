# Citizen QR & JSON Verification Guide (`/verify`)

1. **QR URL Verification:** Scan a record's QR code or paste the QR URL into the **QR Verification URL Helper** on `/verify`. `parseQrVerificationInput()` validates `record` and 64-char `hash` before querying `/api/v1/verify`.
2. **Offline JSON Proof Bundle:** Switch to **Verify Offline (In-Browser WebCrypto)**, pin or enter the Trusted Authority & Witness public keys, and upload a `.btl-proof.json` file or paste its JSON to verify SHA-256, Ed25519, Merkle inclusion, checkpoint, and Witness receipt locally.
