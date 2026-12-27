# Implementation Priority Plan — INCURSION 2027

Ordered by: **(1) Hackathon Judging Impact, (2) Technical Feasibility, (3) Demo Visibility, (4) Security & Reliability, (5) Time Required.**

| Priority | Phase | Scope | Impact / Visibility | Est. Effort |
| --- | --- | --- | --- | --- |
| **P1 (Recommended Next)** | **Hackathon Sprint 1: Zero-Trust Offline Proof Bundle & Client-Side WebCrypto Verifier** | Add `GET /api/v1/records/{id}/proof-bundle` + in-browser Ed25519/SHA-256/Merkle verification tab on `/verify` (works even if Authority API is stopped). | **Very High** — Directly answers the #1 judge question ("trustless verification"). | 2–3 hours |
| **P2** | **Hackathon Sprint 2: Privacy-Preserving Public Redaction** | Mask `recipient_name` on public `GET /api/v1/records*` responses while keeping full view for authenticated tenant officers + salted commitment. | **High** — Closes real PII leakage gap. | 1–2 hours |
| **P3** | **Hackathon Sprint 3: Interactive RFC 9162 Inspector & Printable Certificate** | Add interactive RFC 9162 `SUBPROOF` verifier widget to `/auditor` + printable verified extract card on `/verify`. | **High** — Makes backend RFC 9162 work visible in live demo. | 2 hours |
| **P4** | **Hackathon Sprint 4: Complete EN/HI Bilingual UI & QR Image Upload** | Finish Hindi translations on `/verify`, `/auditor`, `/department`, `/history` + QR image/URL paste helper. | **Medium-High** — Strong accessibility & India-first GovTech polish. | 2 hours |

---

## Highest-Priority Next Implementation Phase (Awaiting Approval)
**Hackathon Sprint 1 — Zero-Trust Offline Proof Bundle & Client-Side WebCrypto Verifier:**
- **Why First:** Turns `/verify` from a server-trusted lookup into a genuinely trustless cryptographic verifier that judges can test offline in the browser, with zero schema changes to the protected 9-record demo DB.
- **Approval Required:** Confirm to proceed with **Hackathon Sprint 1** (or select a different priority order).
