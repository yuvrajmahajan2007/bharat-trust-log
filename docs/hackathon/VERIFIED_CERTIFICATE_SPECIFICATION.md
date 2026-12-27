# Printable Verified Certificate Specification (`/verify`)

- **Eligibility:** Rendered **only** when `POST /api/v1/verify` returns `verified === true`.
- **Included Fields:** Branding, `record_number`, `category`, `version`, `department`, `document_hash`, Ed25519 & Merkle inclusion status, signed checkpoint (`checkpoint_seq`, `tree_size`), Witness receipt status, verification timestamp, QR code (`/verify?record=...&hash=...`), superseded/freshness notices, and legal disclaimer.
- **Privacy & Print:** Omits `recipient_name` (respecting Sprint 2 redaction); `@media print` (`A4 portrait`) hides `header`, `footer`, `nav`, and `.no-print` controls.
