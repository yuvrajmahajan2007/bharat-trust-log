# KMS / HSM Provider Evaluation Matrix

**Date:** 2026-12-18  
**Status:** Evaluation Only — **No External KMS/HSM Integrated**

| Criteria | On-Premises PKCS#11 HSM (e.g., NIC/SDC HSM) | Cloud KMS (AWS KMS / Azure Key Vault / GCP KMS) |
| --- | --- | --- |
| **Custody & Sovereignty** | Full on-prem hardware custody | Cloud-managed FIPS 140-2/3 HSM |
| **Ed25519 Support** | Verify firmware `CKM_EDDSA` support | Verify Ed25519 asymmetric signing availability per region |
| **Key Separation** | Separate slots/partitions for Authority & Witness | Separate IAM-isolated keys/projects |
| **Rotation & Audit** | `KeyProvider` `key_id` versioning + HSM audit log | Versioned key aliases + CloudTrail/Audit Logs |
| **Outage Behavior** | Fail closed (`ExternalKmsHsmAdapter` never falls back to local dev keys) | Fail closed |
