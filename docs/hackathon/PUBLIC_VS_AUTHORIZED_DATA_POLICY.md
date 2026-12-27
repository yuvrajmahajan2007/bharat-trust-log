# Public vs. Authorized Data Policy — Bharat Trust Log

| Data Class | Public Routes (`/records`, `/verify`) | Protected Department Routes (`/records/department/protected*`) |
| --- | --- | --- |
| `record_number`, `log_index`, `title`, `department`, `category`, `issued_by`, `summary` | **Visible** | **Visible (Own Department Only)** |
| `document_hash`, `previous_hash`, `signature_hex`, `public_key_hex`, `merkle_proof` | **Visible** (required for verification) | **Visible** |
| `recipient_name` | **Redacted (`null`, `recipient_redacted=true`)** | **Visible (`ISSUING_OFFICER` / `DEPARTMENT_ADMIN`, same tenant)** |
| Sensitive `metadata` (`aadhaar`, `pan`, `phone`, `email`, `address`, `dob`, `roll_no`, `bank_account`, `passport`) | **Masked (`"[REDACTED]"`)** | **Visible (Own Department Only)** |
| Private keys, `AuthSession` tokens, `password_hash`, `WITNESS_SHARED_SECRET` | **Never Exposed** | **Never Exposed** |
