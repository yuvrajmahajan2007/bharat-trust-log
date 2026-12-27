# Bilingual UI Guide (English + Hindi)

- **Language Switcher:** Located in the sticky top navbar (`EN` | `हिं`) with keyboard focus and `aria-pressed` state.
- **Persistence:** Selection is saved in `localStorage` (`btl_lang`) and applied to `document.documentElement.lang`; defaults to English (`en`) for first-time visitors.
- **Preserved Identifiers:** Record numbers (`BTL-2026-000001`), SHA-256 digests, Ed25519 signatures, and technical terms (`SHA-256`, `Ed25519`, `Merkle Tree`, `Witness`, `RFC 9162`) remain untranslated for accuracy.
