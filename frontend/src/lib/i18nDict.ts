export type Lang = "en" | "hi";

export interface Translations {
  prototypeBanner: string;
  brandSub: string;
  navHome: string;
  navDepartment: string;
  navVerify: string;
  navAuditor: string;
  navHistory: string;
  navAbout: string;
  loginBtn: string;
  logoutBtn: string;
  nodeOnline: string;
  nodeOffline: string;
  nodeConnecting: string;
  heroBadge: string;
  heroSubtitle: string;
  heroDesc: string;
  verifyPlaceholder: string;
  verifyBtn: string;
  deptIssuanceLink: string;
  auditorConsoleLink: string;
  liveTelemetryTitle: string;
  anchoredRecordsLabel: string;
  departmentsLabel: string;
  currentMerkleRootLabel: string;
  waitingBackendMsg: string;
  latestAnchoredRecordLabel: string;
  noRecordsYetMsg: string;
  fourLayerTitle: string;
  fourLayerSub: string;
  pillarShaTitle: string;
  pillarShaDesc: string;
  pillarMerkleTitle: string;
  pillarMerkleDesc: string;
  pillarEd25519Title: string;
  pillarEd25519Desc: string;
  pillarQrTitle: string;
  pillarQrDesc: string;
  recentTitle: string;
  recentSub: string;
  viewAll: string;
  emptyLedgerPrefix: string;
  emptyLedgerDeptLink: string;
  emptyLedgerSuffix: string;
  verifyProofLink: string;
  footerDesc: string;
  footerPortalsTitle: string;
  footerPortalDept: string;
  footerPortalVerify: string;
  footerPortalAuditor: string;
  footerPortalHistory: string;
  footerGuaranteesTitle: string;
  footerCopyright: string;
  footerTagline: string;
  deptPortalBadge: string;
  deptTitle: string;
  deptSub: string;
  viewIssuedLedgerBtn: string;
  officerAuthReqTitle: string;
  officerAuthAnonMsg: string;
  issueHeading: string;
  issueBtn: string;
  deptLoginRequired: string;
  deptGoLogin: string;
  recordTitleLabel: string;
  recordTitlePlaceholder: string;
  deptMinistryLabel: string;
  recordCategoryLabel: string;
  issuingOfficerLabel: string;
  issuingOfficerPlaceholder: string;
  recipientBeneficiaryLabel: string;
  recipientPlaceholder: string;
  recordActionLabel: string;
  actionIssuedOpt: string;
  actionAmendedOpt: string;
  actionRevokedOpt: string;
  parentRecordPlaceholder: string;
  deptRefCodeLabel: string;
  deptRefCodePlaceholder: string;
  officialSummaryLabel: string;
  officialSummaryPlaceholder: string;
  anchoringBtnMsg: string;
  cryptoReceiptTitle: string;
  anchoredBadge: string;
  titleFieldLabel: string;
  citizenQrTitle: string;
  openVerifyPageLink: string;
  cryptoReceiptPlaceholderTitle: string;
  cryptoReceiptPlaceholderDesc: string;
  verifyPortalBadge: string;
  verifyTitle: string;
  verifySub: string;
  verifyAuthBtn: string;
  verifyOnlineTab: string;
  verifyOfflineTab: string;
  recordNumberLabel: string;
  docHashLabel: string;
  docHashPlaceholder: string;
  qrUrlLabel: string;
  qrUrlPlaceholder: string;
  qrParseBtn: string;
  qrScanCameraBtn: string;
  qrStopCameraBtn: string;
  qrUploadImageBtn: string;
  qrLocalDecodeNote: string;
  qrCameraUnavailableErr: string;
  qrCameraPromptMsg: string;
  qrCameraDeniedErr: string;
  qrCameraNotFoundErr: string;
  qrNoCodeInImageErr: string;
  qrDecodedCameraMsg: string;
  offlineUploadBtn: string;
  offlineVerifyBtn: string;
  pinKeysBtn: string;
  trustedAnchorsHeading: string;
  trustedAuthPubLabel: string;
  trustedAuthPubPlaceholder: string;
  trustedWitnessPubLabel: string;
  trustedWitnessPubPlaceholder: string;
  uploadOrPasteLabel: string;
  bundleTextareaPlaceholder: string;
  runningWebCryptoMsg: string;
  offlineVerdictTitle: string;
  offlineLimitationsLabel: string;
  offlineLimitationsBody: string;
  pinSuccessBoth: string;
  pinSuccessAuthOnly: string;
  pinErrorPrefix: string;
  verifyingProofsMsg: string;
  docVerifiedTitle: string;
  verifyFailedTitle: string;
  unableToVerifyTitle: string;
  revokedRecordTitle: string;
  cryptoValidBadge: string;
  invalidNotFoundBadge: string;
  unableToVerifyBadge: string;
  revokedBadge: string;
  witnessedCheckpointLabel: string;
  witnessTreeSizeLabel: string;
  witnessAcceptedAtLabel: string;
  versionNoticeLabel: string;
  scopeOfVerificationLabel: string;
  checkSigHash: string;
  checkMerkle: string;
  checkChain: string;
  logIndexLabel: string;
  downloadBundleBtn: string;
  generatingCertMsg: string;
  generateCertBtn: string;
  deptLabel: string;
  issuedByLabel: string;
  recipientLabel: string;
  recipientProtectedLabel: string;
  recipientRedactedNote: string;
  anchoredAtLabel: string;
  summaryLabel: string;
  merkleInclusionTitle: string;
  siblingStepsLabel: string;
  loadingVerifyPortal: string;
  certPreviewLabel: string;
  certPrintBtn: string;
  certCloseBtn: string;
  certHeaderSub: string;
  certTitle: string;
  certExtractSub: string;
  certVerifiedBadge: string;
  certRevokedBadge: string;
  certUnableBadge: string;
  certInvalidBadge: string;
  certSupersededLabel: string;
  certFreshnessLabel: string;
  certFreshnessMissingCp: string;
  certFreshnessWitnessUnverified: string;
  certRecordIdLabel: string;
  certDocTypeLabel: string;
  certIssuingDeptLabel: string;
  certVerifiedAtLabel: string;
  certSha256Label: string;
  certEd25519Label: string;
  certMerkleLabel: string;
  certCheckpointLabel: string;
  certWitnessLabel: string;
  certScanQrLabel: string;
  certDisclaimerLabel: string;
  certDisclaimerBody: string;
  cryptoGuideTitle: string;
  guideHashQ: string;
  guideHashA: string;
  guideSigQ: string;
  guideSigA: string;
  guideMerkleQ: string;
  guideMerkleA: string;
  guideWitnessQ: string;
  guideWitnessA: string;
  guideOfflineQ: string;
  guideOfflineA: string;
  guideFreshnessQ: string;
  guideFreshnessA: string;
  guideValidMeansQ: string;
  guideValidMeansA: string;
  guideValidNotMeansQ: string;
  guideValidNotMeansA: string;
  auditorBadge: string;
  auditorTitle: string;
  auditorSub: string;
  systemHealthTitle: string;
  refreshBtn: string;
  syncCheckpointBtn: string;
  retryQueueBtn: string;
  auditorSyncingBtn: string;
  auditorIssueSyncBtn: string;
  auditorRetryingBtn: string;
  authorityOnlineBadge: string;
  authorityUnavailableBadge: string;
  authorityApiLabel: string;
  dbConnectivityLabel: string;
  witnessConnectivityLabel: string;
  receiptVerificationLabel: string;
  totalAnchoredRecordsLabel: string;
  activeDepartmentsLabel: string;
  pendingFailedQueueLabel: string;
  failedCountSuffix: string;
  lastSyncedPrefix: string;
  noDeliveriesYet: string;
  logIntegrityLabel: string;
  authKeyFingerprintLabel: string;
  witnessKeyFingerprintLabel: string;
  configuredWitnessUrlLabel: string;
  witnessStatusLabel: string;
  lastWitnessVerifiedLabel: string;
  latestAuthCpTitle: string;
  latestWitnessCpTitle: string;
  treeSizeLabel: string;
  timestampLabel: string;
  noAuthCpYet: string;
  acceptedAtLabel: string;
  witnessOfflineMsg: string;
  noWitnessCpYet: string;
  witnessAlertsTitle: string;
  integrityAlertsTitle: string;
  monitorAlertsTitle: string;
  monitorAlertsEmpty: string;
  monitorColTarget: string;
  monitorColEvidence: string;
  monitorColStatus: string;
  monitorColDetectedAt: string;
  currentMerkleRootCardTitle: string;
  authEd25519PubCardTitle: string;
  deliveryQueueTitle: string;
  queueCountPrefix: string;
  colSeq: string;
  colTreeSize: string;
  colStatus: string;
  colAttempts: string;
  colLastAttempt: string;
  colLastError: string;
  noQueueItems: string;
  auditStreamTitle: string;
  colEvent: string;
  colRecord: string;
  colActor: string;
  colDetails: string;
  colTimestamp: string;
  noAuditEvents: string;
  demoMgmtTitle: string;
  demoMgmtDesc: string;
  resetDemoBtn: string;
  resettingDemoBtn: string;
  confirmResetBtn: string;
  cancelBtn: string;
  rfcBadge: string;
  rfcTitle: string;
  rfcSub: string;
  firstTreeSizeLabel: string;
  secondTreeSizeLabel: string;
  rfcVerifyingBtn: string;
  rfcInspectBtn: string;
  rfcTestTamperBtn: string;
  signedCheckpointsAvail: string;
  rfcInvalidSizesErr: string;
  adversarialCheckLabel: string;
  earlierTreeLabel: string;
  laterTreeLabel: string;
  rfcSubproofNodesLabel: string;
  rfcEmptyProofMsg: string;
  historyBadge: string;
  historyTitle: string;
  historySub: string;
  searchPlaceholder: string;
  searchBtn: string;
  allCategories: string;
  noRecordsFound: string;
  loadingLogMsg: string;
  parentLabel: string;
  issuedByPrefix: string;
  qrCodeBtn: string;
  verifyLinkBtn: string;
  catCertificate: string;
  catLandRecord: string;
  catLicence: string;
  catRtiReply: string;
  catProcurement: string;
  catGrant: string;
  aboutBadge: string;
  aboutTitle: string;
  aboutSub: string;
  aboutDisclaimerLabel: string;
  aboutDisclaimerBody: string;
  aboutWhyTitle: string;
  aboutWhyBody: string;
  aboutPillar1Title: string;
  aboutPillar1Text: string;
  aboutPillar2Title: string;
  aboutPillar2Text: string;
  aboutPillar3Title: string;
  aboutPillar3Text: string;
  aboutPillar4Title: string;
  aboutPillar4Text: string;
  loginTitle: string;
  loginSub: string;
  usernameLabel: string;
  passwordLabel: string;
  signInBtn: string;
  signedInAsLabel: string;
  roleLabel: string;
  departmentLabel: string;
  usernamePlaceholder: string;
}

export const DICT: Record<Lang, Translations> = {
  en: {
    prototypeBanner:
      "PROTOTYPE DEMONSTRATION SYSTEM — Synthetic demonstration data only. Not an official government portal or certified registry.",
    brandSub: "National Transparency Registry (Prototype)",
    navHome: "Home",
    navDepartment: "Department",
    navVerify: "Verify Document",
    navAuditor: "Auditor",
    navHistory: "Record History",
    navAbout: "About",
    loginBtn: "Sign In",
    logoutBtn: "Sign Out",
    nodeOnline: "Log Node Online",
    nodeOffline: "Node Offline",
    nodeConnecting: "Connecting",
    heroBadge: "TRANSPARENCY LOG PROTOTYPE",
    heroSubtitle: "A National Transparency Log for Government Records (Prototype).",
    heroDesc:
      "Every synthetic tender, grant, certificate, land extract, and RTI reply is anchored into an append-only ledger—verifiable using SHA-256, Merkle Trees, Ed25519 signatures, and QR codes.",
    verifyPlaceholder: "Enter Record Number (e.g. BTL-2026-000001) or SHA-256 Hash",
    verifyBtn: "Verify Record",
    deptIssuanceLink: "Department Issuance",
    auditorConsoleLink: "Auditor Merkle Console",
    liveTelemetryTitle: "Live Transparency Telemetry",
    anchoredRecordsLabel: "Anchored Records",
    departmentsLabel: "Departments",
    currentMerkleRootLabel: "Current Merkle Root",
    waitingBackendMsg: "Waiting for backend connection...",
    latestAnchoredRecordLabel: "Latest Anchored Record",
    noRecordsYetMsg: "No records anchored yet",
    fourLayerTitle: "Four-Layer Cryptographic Assurance",
    fourLayerSub:
      "Designed for tamper-evident public governance and zero-trust citizen verification.",
    pillarShaTitle: "SHA-256 Digest",
    pillarShaDesc:
      "Canonical serialization of every record produces a unique, deterministic 256-bit fingerprint.",
    pillarMerkleTitle: "Merkle Tree Log",
    pillarMerkleDesc:
      "Records are anchored as domain-separated leaves with verifiable O(log N) inclusion proofs.",
    pillarEd25519Title: "Ed25519 Signatures",
    pillarEd25519Desc:
      "Every document hash is signed with an asymmetric Ed25519 keypair to authenticate origin.",
    pillarQrTitle: "QR Verification",
    pillarQrDesc:
      "Auto-generated QR codes link physical or PDF certificates directly to live proof checks.",
    recentTitle: "Recently Anchored Records",
    recentSub: "Latest immutable entries appended to the national transparency log.",
    viewAll: "View All",
    emptyLedgerPrefix: "No records anchored yet. Head to the",
    emptyLedgerDeptLink: "Department Dashboard",
    emptyLedgerSuffix: "to issue the first official record.",
    verifyProofLink: "Verify Proof",
    footerDesc:
      "A National Transparency Log for Government Records. Anchoring public documents with SHA-256 digests, Ed25519 signatures, and Merkle Tree inclusion proofs.",
    footerPortalsTitle: "Platform Portals",
    footerPortalDept: "Department Issuance Dashboard",
    footerPortalVerify: "Citizen Document Verification",
    footerPortalAuditor: "Public Auditor Dashboard",
    footerPortalHistory: "Immutable Record History",
    footerGuaranteesTitle: "Cryptographic Guarantees",
    footerCopyright: "© 2026 Bharat Trust Log — Open Public Infrastructure",
    footerTagline: "Cryptographically Verifiable Government Records",
    deptPortalBadge: "Department Issuance Portal (Demo)",
    deptTitle: "Department Dashboard",
    deptSub:
      "Anchor synthetic official records into the SHA-256 + Ed25519 + Merkle transparency log.",
    viewIssuedLedgerBtn: "View Issued Ledger",
    officerAuthReqTitle: "Issuing Officer Authentication Required",
    officerAuthAnonMsg:
      "Sign in as an authenticated ISSUING_OFFICER to issue, amend, or revoke records.",
    issueHeading: "Issue & Anchor New Record",
    issueBtn: "Anchor Record to Transparency Log",
    deptLoginRequired: "Officer authentication (ISSUING_OFFICER role) is required to issue or amend records.",
    deptGoLogin: "Go to Sign In",
    recordTitleLabel: "Record Title *",
    recordTitlePlaceholder: "e.g. National Highway NH-48 Widening Contract Award",
    deptMinistryLabel: "Department / Ministry *",
    recordCategoryLabel: "Record Category *",
    issuingOfficerLabel: "Issuing Officer / Authority *",
    issuingOfficerPlaceholder: "e.g. Joint Secretary (Infrastructure)",
    recipientBeneficiaryLabel: "Recipient / Beneficiary",
    recipientPlaceholder: "e.g. Bharat Infra Corp / Citizen Name",
    recordActionLabel: "Record Action & Versioning",
    actionIssuedOpt: "ISSUED (New Record)",
    actionAmendedOpt: "AMENDED (Linked Correction)",
    actionRevokedOpt: "REVOKED (Linked Revocation)",
    parentRecordPlaceholder: "Parent Record # (e.g. BTL-2026-000003)",
    deptRefCodeLabel: "Department Reference Code (Optional)",
    deptRefCodePlaceholder: "e.g. GOI-PROC-2026-884",
    officialSummaryLabel: "Official Summary / Order Details *",
    officialSummaryPlaceholder: "Provide the official summary, sanction scope, or tender award terms...",
    anchoringBtnMsg: "Hashing, Signing & Anchoring...",
    cryptoReceiptTitle: "Cryptographic Receipt",
    anchoredBadge: "ANCHORED",
    titleFieldLabel: "Title:",
    citizenQrTitle: "Citizen Verification QR Code",
    openVerifyPageLink: "Open Verification Page →",
    cryptoReceiptPlaceholderTitle: "Cryptographic Receipt & QR",
    cryptoReceiptPlaceholderDesc:
      "Submit the issuance form to generate a SHA-256 digest, Ed25519 signature, Merkle Root anchor, and scannable verification QR code.",
    verifyPortalBadge: "Public Verification Portal",
    verifyTitle: "Citizen Document Verification",
    verifySub:
      "Independently verify any anchored record using its Record Number, SHA-256 hash, QR code, or offline proof bundle.",
    verifyAuthBtn: "Verify Authenticity",
    verifyOnlineTab: "Verify Online (API)",
    verifyOfflineTab: "Verify Offline (In-Browser WebCrypto)",
    recordNumberLabel: "Record Number",
    docHashLabel: "Document SHA-256 Hash",
    docHashPlaceholder: "64-character hex digest (optional if Record Number given)",
    qrUrlLabel: "QR Verification URL Helper",
    qrUrlPlaceholder: "Paste QR verification URL (e.g. http://localhost:3000/verify?record=BTL-2026-000001&hash=...)",
    qrParseBtn: "Load & Verify QR URL",
    qrScanCameraBtn: "Scan QR with Camera",
    qrStopCameraBtn: "Stop Camera",
    qrUploadImageBtn: "Upload QR Image (PNG/JPG)",
    qrLocalDecodeNote: "Decodes locally in browser; holder tokens stay in memory only.",
    qrCameraUnavailableErr: "Camera scanning is unavailable in this browser. Upload a QR image (PNG/JPG) or enter the Record ID manually below.",
    qrCameraPromptMsg: "Point your camera at a Bharat Trust Log QR code...",
    qrCameraDeniedErr: "Camera permission was denied. You can upload a QR image (PNG/JPG) or enter the Record ID manually below.",
    qrCameraNotFoundErr: "No accessible camera found on this device. Upload a QR image (PNG/JPG) or enter the Record ID manually below.",
    qrNoCodeInImageErr: "No readable QR code was detected in the uploaded image.",
    qrDecodedCameraMsg: "QR code decoded from camera.",
    offlineUploadBtn: "Upload .btl-proof.json",
    offlineVerifyBtn: "Verify Offline in Browser",
    pinKeysBtn: "Pin Live Node Keys",
    trustedAnchorsHeading: "Trusted Public Key Anchors (Required — Untrusted Bundle Keys Are Never Accepted)",
    trustedAuthPubLabel: "Trusted Authority Ed25519 Public Key (Hex)",
    trustedAuthPubPlaceholder: "64-hex Authority public key",
    trustedWitnessPubLabel: "Trusted Witness Ed25519 Public Key (Hex)",
    trustedWitnessPubPlaceholder: "64-hex Witness public key",
    uploadOrPasteLabel: "Upload or Paste Proof Bundle (.btl-proof.json)",
    bundleTextareaPlaceholder: "Paste exported .btl-proof.json here...",
    runningWebCryptoMsg: "Running WebCrypto Verification...",
    offlineVerdictTitle: "Offline WebCrypto Verdict",
    offlineLimitationsLabel: "Checkpoint Freshness & Offline Limitations:",
    offlineLimitationsBody:
      "Offline verification proves integrity and inclusion in the embedded checkpoint relative to your pinned public keys. It does not prove factual truth, legal ownership, or that no newer amendment or revocation was issued after checkpoint",
    pinSuccessBoth: "Pinned Authority & Witness public keys from live node for offline verification.",
    pinSuccessAuthOnly:
      "Pinned Authority key (Witness key unavailable — Witness receipt trust check will report UNTRUSTED).",
    pinErrorPrefix: "Could not fetch live keys",
    verifyingProofsMsg: "Verifying Cryptographic Proofs...",
    docVerifiedTitle: "Document Verified",
    verifyFailedTitle: "Verification Failed",
    unableToVerifyTitle: "Unable to Verify Independently",
    revokedRecordTitle: "Record Revoked",
    cryptoValidBadge: "VALID",
    invalidNotFoundBadge: "INVALID",
    unableToVerifyBadge: "UNABLE TO VERIFY",
    revokedBadge: "REVOKED",
    witnessedCheckpointLabel: "Witnessed Checkpoint",
    witnessTreeSizeLabel: "Tree Size",
    witnessAcceptedAtLabel: "Witnessed At",
    versionNoticeLabel: "Version Notice:",
    scopeOfVerificationLabel: "Scope of Verification:",
    checkSigHash: "Ed25519 Signature & Hash",
    checkMerkle: "Merkle Inclusion Proof",
    checkChain: "Hash Chain Link",
    logIndexLabel: "Log Index",
    downloadBundleBtn: "Download .btl-proof.json",
    generatingCertMsg: "Preparing Certificate...",
    generateCertBtn: "Generate Verified Certificate",
    deptLabel: "Department",
    issuedByLabel: "Issued By",
    recipientLabel: "Recipient",
    recipientProtectedLabel: "Recipient (Privacy Protected)",
    recipientRedactedNote: "Redacted in public view (Authorized department access only)",
    anchoredAtLabel: "Anchored At",
    summaryLabel: "Summary",
    merkleInclusionTitle: "Merkle Inclusion Proof",
    siblingStepsLabel: "sibling step(s)",
    loadingVerifyPortal: "Loading verification portal...",
    certPreviewLabel: "A4 Printable Verified Certificate Preview",
    certPrintBtn: "Print / Save as PDF (A4)",
    certCloseBtn: "Close",
    certHeaderSub: "Bharat Trust Log — National Transparency Log Prototype",
    certTitle: "Cryptographic Verification Certificate",
    certExtractSub: "Public Verification Extract (Personal Recipient Details Redacted)",
    certVerifiedBadge: "VALID",
    certRevokedBadge: "REVOKED",
    certUnableBadge: "UNABLE TO VERIFY",
    certInvalidBadge: "INVALID",
    certSupersededLabel: "Superseded Version Notice:",
    certFreshnessLabel: "Checkpoint Freshness Notice:",
    certFreshnessMissingCp:
      "Latest signed checkpoint does not yet cover this record's log index; sync a new checkpoint on /auditor.",
    certFreshnessWitnessUnverified:
      "Independent Witness receipt freshness could not be confirmed at print time.",
    certRecordIdLabel: "Record Identifier",
    certDocTypeLabel: "Document Type & Version",
    certIssuingDeptLabel: "Issuing Department",
    certVerifiedAtLabel: "Verified At (UTC)",
    certSha256Label: "SHA-256 Document Hash",
    certEd25519Label: "Ed25519 Signature",
    certMerkleLabel: "Merkle Inclusion",
    certCheckpointLabel: "Signed Checkpoint",
    certWitnessLabel: "Witness Receipt",
    certScanQrLabel: "Scan to Re-Verify Publicly",
    certDisclaimerLabel: "Verification Scope & Legal Disclaimer:",
    certDisclaimerBody:
      "This certificate demonstrates cryptographic verification of the referenced record and its inclusion in an authenticated transparency log checkpoint. It does not independently establish the factual truth, legal ownership or legal validity of the underlying document.",
    cryptoGuideTitle: "How Verification Works (Plain-Language Guide)",
    guideHashQ: "What is a document hash (SHA-256)?",
    guideHashA: "A unique 64-character digital fingerprint of the record's canonical fields. Even a 1-character edit produces a completely different SHA-256 hash.",
    guideSigQ: "What does an Ed25519 signature prove?",
    guideSigA: "It proves the record's SHA-256 hash was signed by the Authority's private Ed25519 key matching the trusted public key.",
    guideMerkleQ: "What is a Merkle inclusion proof?",
    guideMerkleA: "A compact cryptographic path showing the record belongs to a specific Merkle Tree root without needing to download the entire database.",
    guideWitnessQ: "What does the Independent Witness do?",
    guideWitnessA: "A separate service with its own database and Ed25519 key that verifies monotonic growth, rejects rollback/forks, and issues signed acceptance receipts.",
    guideOfflineQ: "What does offline verification mean?",
    guideOfflineA: "Your browser runs WebCrypto SHA-256, Ed25519, and Merkle checks locally on a .btl-proof.json bundle—even if the Authority server is offline.",
    guideFreshnessQ: "What does checkpoint freshness mean?",
    guideFreshnessA: "Offline proofs only prove inclusion up to the embedded checkpoint's timestamp; newer amendments or revocations require checking online.",
    guideValidMeansQ: "What does a VALID result establish?",
    guideValidMeansA: "It establishes mathematical integrity and authenticity relative to the trusted Authority and Witness public keys since anchoring.",
    guideValidNotMeansQ: "What does a VALID result NOT establish?",
    guideValidNotMeansA: "It does NOT prove factual truth, legal ownership, or official government certification of the underlying document.",
    auditorBadge: "Independent Oversight Console",
    auditorTitle: "Auditor Dashboard",
    auditorSub:
      "Inspect System Health, live Merkle Tree Root, Ed25519 key fingerprints, Witness receipts, RFC 9162 consistency, and audit alerts.",
    systemHealthTitle: "System Health & Reliability",
    refreshBtn: "Refresh Telemetry",
    syncCheckpointBtn: "Sync Witness Checkpoint",
    retryQueueBtn: "Retry Pending Queue",
    auditorSyncingBtn: "Syncing Checkpoint...",
    auditorIssueSyncBtn: "Issue & Witness Checkpoint",
    auditorRetryingBtn: "Retrying Queue...",
    authorityOnlineBadge: "AUTHORITY ONLINE",
    authorityUnavailableBadge: "AUTHORITY UNAVAILABLE",
    authorityApiLabel: "Authority API",
    dbConnectivityLabel: "Database Connectivity",
    witnessConnectivityLabel: "Witness Connectivity",
    receiptVerificationLabel: "Receipt Verification",
    totalAnchoredRecordsLabel: "Total Anchored Records",
    activeDepartmentsLabel: "Active Departments",
    pendingFailedQueueLabel: "Pending / Failed Queue",
    failedCountSuffix: "failed",
    lastSyncedPrefix: "Last synced:",
    noDeliveriesYet: "No deliveries yet",
    logIntegrityLabel: "Log Integrity",
    authKeyFingerprintLabel: "Authority Key Fingerprint",
    witnessKeyFingerprintLabel: "Witness Key Fingerprint",
    configuredWitnessUrlLabel: "Configured Witness URL",
    witnessStatusLabel: "Witness Status",
    lastWitnessVerifiedLabel: "Last Successful Witness Verification:",
    latestAuthCpTitle: "Latest Authority Checkpoint",
    latestWitnessCpTitle: "Latest Witnessed Checkpoint",
    treeSizeLabel: "Tree Size:",
    timestampLabel: "Timestamp:",
    noAuthCpYet: "No authority checkpoints issued yet. Click \"Issue & Witness Checkpoint\".",
    acceptedAtLabel: "Accepted At:",
    witnessOfflineMsg:
      "Witness service is OFFLINE / UNREACHABLE. Authority checkpoints cannot be independently verified until the witness recovers.",
    noWitnessCpYet: "No checkpoints witnessed yet.",
    witnessAlertsTitle: "Independent Witness Rejection Alerts",
    integrityAlertsTitle: "Cryptographic Integrity Alerts",
    monitorAlertsTitle: "Automatic Background Monitor Alerts",
    monitorAlertsEmpty: "No saved monitor alerts.",
    monitorColTarget: "Affected Target",
    monitorColEvidence: "Evidence",
    monitorColStatus: "Status",
    monitorColDetectedAt: "Detected At",
    currentMerkleRootCardTitle: "Current Merkle Tree Root (SHA-256)",
    authEd25519PubCardTitle: "Authority Ed25519 Public Key",
    deliveryQueueTitle: "Persistent Witness Delivery Queue",
    queueCountPrefix: "Pending / Retrying / Failed:",
    colSeq: "Seq",
    colTreeSize: "Tree Size",
    colStatus: "Status",
    colAttempts: "Attempts",
    colLastAttempt: "Last Attempt / Witnessed",
    colLastError: "Last Error",
    noQueueItems: "No checkpoints in delivery queue yet.",
    auditStreamTitle: "Append-Only Audit Event Stream",
    colEvent: "Event",
    colRecord: "Record",
    colActor: "Actor",
    colDetails: "Details",
    colTimestamp: "Timestamp",
    noAuditEvents: "No audit events recorded yet.",
    demoMgmtTitle: "Demonstration Data Management (Non-Production Only)",
    demoMgmtDesc:
      "Backs up current records and checkpoints to a JSON file on the server before restoring the 6 baseline synthetic demonstration records.",
    resetDemoBtn: "Reset Demo Dataset",
    resettingDemoBtn: "Backing up & Resetting...",
    confirmResetBtn: "Confirm Backup & Reset",
    cancelBtn: "Cancel",
    rfcBadge: "RFC 9162 Compact Consistency Inspector",
    rfcTitle: "Verify Append-Only Tree Growth (O(log N) SUBPROOF)",
    rfcSub:
      "Compare any two tree sizes or signed checkpoints from the real transparency log without rewriting history.",
    firstTreeSizeLabel: "First Tree Size (M)",
    secondTreeSizeLabel: "Second Tree Size (N)",
    rfcVerifyingBtn: "Verifying...",
    rfcInspectBtn: "Inspect Consistency",
    rfcTestTamperBtn: "Test Tampered Proof",
    signedCheckpointsAvail: "Signed Checkpoints Available:",
    rfcInvalidSizesErr: "Invalid tree sizes: first_size must be <= second_size.",
    adversarialCheckLabel: "Adversarial Check",
    earlierTreeLabel: "Earlier Tree",
    laterTreeLabel: "Later Tree",
    rfcSubproofNodesLabel: "RFC 9162 SUBPROOF Nodes",
    rfcEmptyProofMsg: "Empty proof (expected for M = 0 or M = N).",
    historyBadge: "Public Ledger Explorer",
    historyTitle: "Record History",
    historySub: "Browse all anchored synthetic records in reverse chronological log order.",
    searchPlaceholder: "Search title, ID, or hash...",
    searchBtn: "Search",
    allCategories: "All Categories",
    noRecordsFound: "No matching records found in the transparency log.",
    loadingLogMsg: "Loading transparency log...",
    parentLabel: "Parent:",
    issuedByPrefix: "Issued by",
    qrCodeBtn: "QR Code",
    verifyLinkBtn: "Verify",
    catCertificate: "Certificate",
    catLandRecord: "Land Record",
    catLicence: "Licence",
    catRtiReply: "RTI Reply",
    catProcurement: "Public Procurement",
    catGrant: "Public Grant",
    aboutBadge: "Platform Architecture",
    aboutTitle: "About Bharat Trust Log",
    aboutSub:
      "A proof-of-concept transparency log for public records built on open cryptographic primitives.",
    aboutDisclaimerLabel: "Prototype Disclaimer:",
    aboutDisclaimerBody:
      "Bharat Trust Log is a technical demonstration and proof-of-concept. It is not officially approved, certified, or integrated with any government department or statutory registry.",
    aboutWhyTitle: "Why a Transparency Log?",
    aboutWhyBody:
      "Public trust depends on verifiable records. Traditional portals store documents in mutable databases where silent edits or backdating are hard to detect. Bharat Trust Log borrows the Certificate Transparency model: every synthetic tender, grant, certificate, land record, and RTI reply is canonically hashed, chained to its predecessor, signed with Ed25519, and anchored into a SHA-256 Merkle Tree with external Witness checkpointing.",
    aboutPillar1Title: "Canonical SHA-256 Hashing",
    aboutPillar1Text:
      "Every record's fields are serialized deterministically (sorted keys, UTF-8) before computing its 256-bit SHA-256 digest.",
    aboutPillar2Title: "Domain-Separated Merkle Tree",
    aboutPillar2Text:
      "Leaves use a 0x00 prefix and internal nodes use a 0x01 prefix, preventing second-preimage attacks and enabling verifiable inclusion proofs.",
    aboutPillar3Title: "Independent Ed25519 Identities",
    aboutPillar3Text:
      "Authority and Witness maintain separate Ed25519 keypairs. Authority signs records and checkpoints; Witness signs acceptance receipts.",
    aboutPillar4Title: "Instant QR Citizen Verification",
    aboutPillar4Text:
      "Every anchored record produces a PNG QR code encoding its record number and SHA-256 hash for one-scan verification.",
    loginTitle: "Authorized Officer & Auditor Sign In",
    loginSub: "Authenticate with synthetic demo credentials to access protected departmental actions.",
    usernameLabel: "Username",
    passwordLabel: "Password",
    signInBtn: "Sign In",
    signedInAsLabel: "Signed in as",
    roleLabel: "Role:",
    departmentLabel: "Department:",
    usernamePlaceholder: "e.g. officer.revenue",
  },
  hi: {
    prototypeBanner:
      "प्रोटोटाइप प्रदर्शन प्रणाली — केवल सिंथेटिक प्रदर्शन डेटा। यह कोई आधिकारिक सरकारी पोर्टल या प्रमाणित रजिस्ट्री नहीं है।",
    brandSub: "राष्ट्रीय पारदर्शिता रजिस्ट्री (प्रोटोटाइप)",
    navHome: "मुख्य पृष्ठ",
    navDepartment: "विभाग डैशबोर्ड",
    navVerify: "दस्तावेज़ सत्यापन",
    navAuditor: "ऑडिटर कंसोल",
    navHistory: "रिकॉर्ड इतिहास",
    navAbout: "परिचय",
    loginBtn: "लॉग इन",
    logoutBtn: "लॉग आउट",
    nodeOnline: "लॉग नोड ऑनलाइन",
    nodeOffline: "नोड ऑफ़लाइन",
    nodeConnecting: "कनेक्ट हो रहा है",
    heroBadge: "पारदर्शिता लॉग प्रोटोटाइप",
    heroSubtitle: "सरकारी अभिलेखों के लिए राष्ट्रीय पारदर्शिता लॉग (प्रोटोटाइप)।",
    heroDesc:
      "प्रत्येक सिंथेटिक निविदा, अनुदान, प्रमाणपत्र, भूमि रिकॉर्ड, लाइसेंस और आरटीआई उत्तर को SHA-256, Merkle Tree, Ed25519 हस्ताक्षर और QR कोड के साथ अपरिवर्तनीय लॉग में दर्ज किया जाता है।",
    verifyPlaceholder: "रिकॉर्ड संख्या (जैसे BTL-2026-000001) या SHA-256 हैश दर्ज करें",
    verifyBtn: "रिकॉर्ड सत्यापित करें",
    deptIssuanceLink: "विभाग जारी करने का पोर्टल",
    auditorConsoleLink: "ऑडिटर Merkle कंसोल",
    liveTelemetryTitle: "लाइव पारदर्शिता टेलीमेट्री",
    anchoredRecordsLabel: "दर्ज रिकॉर्ड",
    departmentsLabel: "विभाग",
    currentMerkleRootLabel: "वर्तमान Merkle Root",
    waitingBackendMsg: "बैकएंड कनेक्शन की प्रतीक्षा है...",
    latestAnchoredRecordLabel: "नवीनतम दर्ज रिकॉर्ड",
    noRecordsYetMsg: "अभी तक कोई रिकॉर्ड दर्ज नहीं है",
    fourLayerTitle: "चार-स्तरीय क्रिप्टोग्राफ़िक सुरक्षा",
    fourLayerSub:
      "छेड़छाड़-रोधी सार्वजनिक शासन और शून्य-विश्वास (zero-trust) नागरिक सत्यापन के लिए निर्मित।",
    pillarShaTitle: "SHA-256 डाइजेस्ट",
    pillarShaDesc:
      "प्रत्येक रिकॉर्ड का मानकीकृत क्रमबद्ध डेटा एक अनूठा, निश्चित 256-बिट डिजिटल फ़िंगरप्रिंट उत्पन्न करता है।",
    pillarMerkleTitle: "Merkle Tree लॉग",
    pillarMerkleDesc:
      "रिकॉर्ड को सत्यापन योग्य O(log N) समावेशन प्रमाणों (inclusion proofs) के साथ Merkle Tree में सुरक्षित किया जाता है।",
    pillarEd25519Title: "Ed25519 हस्ताक्षर",
    pillarEd25519Desc:
      "उद्गम की प्रामाणिकता सिद्ध करने के लिए प्रत्येक दस्तावेज़ हैश पर Ed25519 कुंजी से हस्ताक्षर किए जाते हैं।",
    pillarQrTitle: "QR सत्यापन",
    pillarQrDesc:
      "स्वतः निर्मित QR कोड भौतिक या PDF प्रमाणपत्रों को सीधे लाइव प्रमाण जांच से जोड़ते हैं।",
    recentTitle: "हाल ही में दर्ज रिकॉर्ड",
    recentSub: "राष्ट्रीय पारदर्शिता लॉग में जोड़े गए नवीनतम अपरिवर्तनीय अभिलेख।",
    viewAll: "सभी देखें",
    emptyLedgerPrefix: "अभी तक कोई रिकॉर्ड दर्ज नहीं है। पहला आधिकारिक रिकॉर्ड जारी करने के लिए",
    emptyLedgerDeptLink: "विभाग डैशबोर्ड",
    emptyLedgerSuffix: "पर जाएं।",
    verifyProofLink: "प्रमाण सत्यापित करें",
    footerDesc:
      "सरकारी अभिलेखों के लिए राष्ट्रीय पारदर्शिता लॉग। सार्वजनिक दस्तावेज़ों को SHA-256 डाइजेस्ट, Ed25519 हस्ताक्षर और Merkle Tree प्रमाणों के साथ सुरक्षित करना।",
    footerPortalsTitle: "प्लेटफ़ॉर्म पोर्टल",
    footerPortalDept: "विभाग जारी करने का डैशबोर्ड",
    footerPortalVerify: "नागरिक दस्तावेज़ सत्यापन",
    footerPortalAuditor: "सार्वजनिक ऑडिटर डैशबोर्ड",
    footerPortalHistory: "अपरिवर्तनीय रिकॉर्ड इतिहास",
    footerGuaranteesTitle: "क्रिप्टोग्राफ़िक गारंटी",
    footerCopyright: "© 2026 भारत ट्रस्ट लॉग — ओपन पब्लिक इंफ्रास्ट्रक्चर",
    footerTagline: "क्रिप्टोग्राफ़िक रूप से सत्यापन योग्य सरकारी अभिलेख",
    deptPortalBadge: "विभाग जारी करने का पोर्टल (डेमो)",
    deptTitle: "विभाग डैशबोर्ड",
    deptSub: "SHA-256 + Ed25519 + Merkle पारदर्शिता लॉग में नए सिंथेटिक रिकॉर्ड दर्ज करें।",
    viewIssuedLedgerBtn: "जारी किया गया लेज़र देखें",
    officerAuthReqTitle: "जारीकर्ता अधिकारी प्रमाणीकरण आवश्यक",
    officerAuthAnonMsg:
      "रिकॉर्ड जारी करने, संशोधन करने या निरस्त करने के लिए प्रमाणित ISSUING_OFFICER के रूप में साइन इन करें।",
    issueHeading: "नया रिकॉर्ड जारी और एंकर करें",
    issueBtn: "पारदर्शिता लॉग में रिकॉर्ड दर्ज करें",
    deptLoginRequired: "रिकॉर्ड जारी करने या संशोधन करने के लिए अधिकारी प्रमाणीकरण (ISSUING_OFFICER) आवश्यक है।",
    deptGoLogin: "साइन इन पृष्ठ पर जाएं",
    recordTitleLabel: "रिकॉर्ड शीर्षक *",
    recordTitlePlaceholder: "जैसे राष्ट्रीय राजमार्ग NH-48 चौड़ीकरण अनुबंध आदेश",
    deptMinistryLabel: "विभाग / मंत्रालय *",
    recordCategoryLabel: "रिकॉर्ड श्रेणी *",
    issuingOfficerLabel: "जारीकर्ता अधिकारी / प्राधिकरण *",
    issuingOfficerPlaceholder: "जैसे संयुक्त सचिव (बुनियादी ढांचा)",
    recipientBeneficiaryLabel: "प्राप्तकर्ता / लाभार्थी",
    recipientPlaceholder: "जैसे भारत इंफ्रा कॉर्प / नागरिक का नाम",
    recordActionLabel: "रिकॉर्ड कार्रवाई और संस्करण",
    actionIssuedOpt: "ISSUED (नया रिकॉर्ड)",
    actionAmendedOpt: "AMENDED (संबद्ध संशोधन)",
    actionRevokedOpt: "REVOKED (संबद्ध निरस्तीकरण)",
    parentRecordPlaceholder: "मूल रिकॉर्ड संख्या (जैसे BTL-2026-000003)",
    deptRefCodeLabel: "विभागीय संदर्भ कोड (वैकल्पिक)",
    deptRefCodePlaceholder: "जैसे GOI-PROC-2026-884",
    officialSummaryLabel: "आधिकारिक सारांश / आदेश विवरण *",
    officialSummaryPlaceholder: "आधिकारिक सारांश, स्वीकृति सीमा या अनुबंध शर्तें लिखें...",
    anchoringBtnMsg: "हैशिंग, हस्ताक्षर और एंकरिंग हो रही है...",
    cryptoReceiptTitle: "क्रिप्टोग्राफ़िक रसीद",
    anchoredBadge: "दर्ज (ANCHORED)",
    titleFieldLabel: "शीर्षक:",
    citizenQrTitle: "नागरिक सत्यापन QR कोड",
    openVerifyPageLink: "सत्यापन पृष्ठ खोलें →",
    cryptoReceiptPlaceholderTitle: "क्रिप्टोग्राफ़िक रसीद और QR",
    cryptoReceiptPlaceholderDesc:
      "SHA-256 डाइजेस्ट, Ed25519 हस्ताक्षर, Merkle Root एंकर और स्कैन करने योग्य QR कोड बनाने के लिए फ़ॉर्म सबमिट करें।",
    verifyPortalBadge: "नागरिक सत्यापन पोर्टल",
    verifyTitle: "नागरिक दस्तावेज़ सत्यापन",
    verifySub: "रिकॉर्ड संख्या, SHA-256 हैश, QR कोड या ऑफ़लाइन प्रूफ़ बंडल द्वारा किसी भी रिकॉर्ड की प्रामाणिकता जांचें।",
    verifyAuthBtn: "प्रामाणिकता सत्यापित करें",
    verifyOnlineTab: "ऑनलाइन सत्यापन (API)",
    verifyOfflineTab: "ऑफ़लाइन सत्यापन (ब्राउज़र WebCrypto)",
    recordNumberLabel: "रिकॉर्ड संख्या",
    docHashLabel: "दस्तावेज़ SHA-256 हैश",
    docHashPlaceholder: "64-अक्षर का हेक्स डाइजेस्ट (यदि रिकॉर्ड संख्या दी गई हो तो वैकल्पिक)",
    qrUrlLabel: "QR सत्यापन URL सहायता",
    qrUrlPlaceholder: "QR सत्यापन URL पेस्ट करें (जैसे http://localhost:3000/verify?record=BTL-2026-000001&hash=...)",
    qrParseBtn: "QR URL लोड और सत्यापित करें",
    qrScanCameraBtn: "कैमरे से QR स्कैन करें",
    qrStopCameraBtn: "कैमरा बंद करें",
    qrUploadImageBtn: "QR छवि अपलोड करें (PNG/JPG)",
    qrLocalDecodeNote: "ब्राउज़र में स्थानीय रूप से डिकोड होता है; होल्डर टोकन केवल मेमोरी में रहते हैं।",
    qrCameraUnavailableErr: "इस ब्राउज़र में कैमरा स्कैनिंग उपलब्ध नहीं है। नीचे QR छवि (PNG/JPG) अपलोड करें या रिकॉर्ड ID मैन्युअल रूप से दर्ज करें।",
    qrCameraPromptMsg: "अपने कैमरे को Bharat Trust Log QR कोड पर केंद्रित करें...",
    qrCameraDeniedErr: "कैमरा अनुमति अस्वीकृत की गई। आप नीचे QR छवि (PNG/JPG) अपलोड कर सकते हैं या रिकॉर्ड ID मैन्युअल रूप से दर्ज कर सकते हैं।",
    qrCameraNotFoundErr: "इस डिवाइस पर कोई सुलभ कैमरा नहीं मिला। नीचे QR छवि (PNG/JPG) अपलोड करें या रिकॉर्ड ID मैन्युअल रूप से दर्ज करें।",
    qrNoCodeInImageErr: "अपलोड की गई छवि में कोई पठनीय QR कोड नहीं मिला।",
    qrDecodedCameraMsg: "कैमरे से QR कोड डिकोड हो गया।",
    offlineUploadBtn: ".btl-proof.json अपलोड करें",
    offlineVerifyBtn: "ब्राउज़र में ऑफ़लाइन सत्यापित करें",
    pinKeysBtn: "लाइव नोड कुंजियाँ पिन करें",
    trustedAnchorsHeading: "विश्वसनीय सार्वजनिक कुंजी एंकर (आवश्यक — अविश्वसनीय बंडल कुंजियाँ स्वीकार नहीं की जातीं)",
    trustedAuthPubLabel: "विश्वसनीय Authority Ed25519 सार्वजनिक कुंजी (Hex)",
    trustedAuthPubPlaceholder: "64-अक्षर हेक्स Authority सार्वजनिक कुंजी",
    trustedWitnessPubLabel: "विश्वसनीय Witness Ed25519 सार्वजनिक कुंजी (Hex)",
    trustedWitnessPubPlaceholder: "64-अक्षर हेक्स Witness सार्वजनिक कुंजी",
    uploadOrPasteLabel: "प्रूफ़ बंडल (.btl-proof.json) अपलोड या पेस्ट करें",
    bundleTextareaPlaceholder: "निर्यातित .btl-proof.json यहाँ पेस्ट करें...",
    runningWebCryptoMsg: "WebCrypto सत्यापन चल रहा है...",
    offlineVerdictTitle: "ऑफ़लाइन WebCrypto निर्णय",
    offlineLimitationsLabel: "चेकपॉइंट नवीनता और ऑफ़लाइन सीमाएं:",
    offlineLimitationsBody:
      "ऑफ़लाइन सत्यापन आपकी पिन की गई सार्वजनिक कुंजियों के सापेक्ष शामिल चेकपॉइंट तक अखंडता साबित करता है। यह तथ्यात्मक सत्य, कानूनी स्वामित्व या चेकपॉइंट के बाद जारी नए संशोधन/निरस्तीकरण को साबित नहीं करता",
    pinSuccessBoth: "ऑफ़लाइन सत्यापन के लिए लाइव नोड से Authority और Witness सार्वजनिक कुंजियाँ पिन की गईं।",
    pinSuccessAuthOnly:
      "Authority कुंजी पिन की गई (Witness कुंजी अनुपलब्ध — Witness रसीद जांच UNTRUSTED दिखाएगी)।",
    pinErrorPrefix: "लाइव कुंजियाँ प्राप्त नहीं हो सकीं",
    verifyingProofsMsg: "क्रिप्टोग्राफ़िक प्रमाण सत्यापित हो रहे हैं...",
    docVerifiedTitle: "दस्तावेज़ सत्यापित",
    verifyFailedTitle: "सत्यापन विफल",
    unableToVerifyTitle: "स्वतंत्र रूप से सत्यापन करने में असमर्थ",
    revokedRecordTitle: "अभिलेख निरस्त (REVOKED)",
    cryptoValidBadge: "मान्य (VALID)",
    invalidNotFoundBadge: "अमान्य (INVALID)",
    unableToVerifyBadge: "सत्यापन असमर्थ (UNABLE TO VERIFY)",
    revokedBadge: "निरस्त (REVOKED)",
    witnessedCheckpointLabel: "साक्षीकृत चेकपॉइंट",
    witnessTreeSizeLabel: "ट्री आकार",
    witnessAcceptedAtLabel: "साक्षी समय",
    versionNoticeLabel: "संस्करण सूचना:",
    scopeOfVerificationLabel: "सत्यापन का दायरा:",
    checkSigHash: "Ed25519 हस्ताक्षर और हैश",
    checkMerkle: "Merkle समावेशन प्रमाण",
    checkChain: "हैश चेन लिंक",
    logIndexLabel: "लॉग इंडेक्स",
    downloadBundleBtn: ".btl-proof.json डाउनलोड करें",
    generatingCertMsg: "प्रमाणपत्र तैयार हो रहा है...",
    generateCertBtn: "सत्यापित प्रमाणपत्र बनाएं",
    deptLabel: "विभाग",
    issuedByLabel: "जारीकर्ता",
    recipientLabel: "प्राप्तकर्ता",
    recipientProtectedLabel: "प्राप्तकर्ता (गोपनीयता सुरक्षित)",
    recipientRedactedNote: "सार्वजनिक दृश्य में छिपाया गया (केवल अधिकृत विभागीय पहुंच)",
    anchoredAtLabel: "दर्ज समय",
    summaryLabel: "सारांश",
    merkleInclusionTitle: "Merkle समावेशन प्रमाण",
    siblingStepsLabel: "सहयोगी चरण",
    loadingVerifyPortal: "सत्यापन पोर्टल लोड हो रहा है...",
    certPreviewLabel: "A4 प्रिंट करने योग्य सत्यापित प्रमाणपत्र पूर्वावलोकन",
    certPrintBtn: "प्रिंट / PDF सहेजें (A4)",
    certCloseBtn: "बंद करें",
    certHeaderSub: "भारत ट्रस्ट लॉग — राष्ट्रीय पारदर्शिता लॉग प्रोटोटाइप",
    certTitle: "क्रिप्टोग्राफ़िक सत्यापन प्रमाणपत्र",
    certExtractSub: "सार्वजनिक सत्यापन उद्धरण (व्यक्तिगत प्राप्तकर्ता विवरण छिपाए गए)",
    certVerifiedBadge: "मान्य (VALID)",
    certRevokedBadge: "निरस्त (REVOKED)",
    certUnableBadge: "सत्यापन असमर्थ (UNABLE TO VERIFY)",
    certInvalidBadge: "अमान्य (INVALID)",
    certSupersededLabel: "प्रतिस्थापित संस्करण सूचना:",
    certFreshnessLabel: "चेकपॉइंट नवीनता सूचना:",
    certFreshnessMissingCp:
      "नवीनतम हस्ताक्षरित चेकपॉइंट अभी इस रिकॉर्ड के लॉग इंडेक्स को कवर नहीं करता है; /auditor पर नया चेकपॉइंट सिंक करें।",
    certFreshnessWitnessUnverified:
      "प्रिंट करते समय Independent Witness रसीद की नवीनता की पुष्टि नहीं हो सकी।",
    certRecordIdLabel: "रिकॉर्ड पहचानकर्ता",
    certDocTypeLabel: "दस्तावेज़ प्रकार और संस्करण",
    certIssuingDeptLabel: "जारीकर्ता विभाग",
    certVerifiedAtLabel: "सत्यापन समय (UTC)",
    certSha256Label: "SHA-256 दस्तावेज़ हैश",
    certEd25519Label: "Ed25519 हस्ताक्षर",
    certMerkleLabel: "Merkle समावेशन",
    certCheckpointLabel: "हस्ताक्षरित चेकपॉइंट",
    certWitnessLabel: "Witness रसीद",
    certScanQrLabel: "सार्वजनिक पुनः सत्यापन के लिए स्कैन करें",
    certDisclaimerLabel: "सत्यापन दायरा और कानूनी अस्वीकरण:",
    certDisclaimerBody:
      "यह प्रमाणपत्र संदर्भित रिकॉर्ड के क्रिप्टोग्राफ़िक सत्यापन और प्रमाणित पारदर्शिता लॉग चेकपॉइंट में उसके समावेश को दर्शाता है। यह मूल दस्तावेज़ के तथ्यात्मक सत्य, कानूनी स्वामित्व या वैधानिक वैधता को स्वतंत्र रूप से स्थापित नहीं करता है।",
    cryptoGuideTitle: "सत्यापन कैसे काम करता है (सरल भाषा में मार्गदर्शिका)",
    guideHashQ: "दस्तावेज़ हैश (SHA-256) क्या है?",
    guideHashA: "यह रिकॉर्ड के मुख्य डेटा का 64-अक्षर का अनूठा डिजिटल फ़िंगरप्रिंट है। 1 अक्षर बदलने पर भी पूरा SHA-256 हैश बदल जाता है।",
    guideSigQ: "Ed25519 हस्ताक्षर क्या साबित करता है?",
    guideSigA: "यह साबित करता है कि दस्तावेज़ का SHA-256 हैश विश्वसनीय सार्वजनिक कुंजी से मेल खाने वाली Authority की निजी Ed25519 कुंजी द्वारा हस्ताक्षरित है।",
    guideMerkleQ: "Merkle inclusion proof क्या है?",
    guideMerkleA: "यह एक संक्षिप्त क्रिप्टोग्राफ़िक प्रमाण है जो पूरे डेटाबेस को डाउनलोड किए बिना दिखाता है कि रिकॉर्ड किसी विशेष Merkle Tree root में शामिल है।",
    guideWitnessQ: "Independent Witness क्या करता है?",
    guideWitnessA: "यह अपने अलग डेटाबेस और Ed25519 कुंजी वाली एक स्वतंत्र सेवा है जो लॉग के क्रमिक विस्तार को सत्यापित करती है, रोलबैक/फोर्क को रोकती है, और हस्ताक्षरित रसीद देती है।",
    guideOfflineQ: "ऑफ़लाइन सत्यापन का क्या अर्थ है?",
    guideOfflineA: "आपका ब्राउज़र .btl-proof.json बंडल पर स्थानीय रूप से WebCrypto SHA-256, Ed25519 और Merkle जांच चलाता है—भले ही Authority सर्वर बंद हो।",
    guideFreshnessQ: "Checkpoint freshness का क्या अर्थ है?",
    guideFreshnessA: "ऑफ़लाइन प्रमाण केवल शामिल किए गए चेकपॉइंट के समय तक की स्थिति दिखाते हैं; नए संशोधन या निरस्तीकरण की जांच के लिए ऑनलाइन सत्यापन आवश्यक है।",
    guideValidMeansQ: "VALID परिणाम वास्तव में क्या साबित करता है?",
    guideValidMeansA: "यह विश्वसनीय Authority और Witness कुंजियों के सापेक्ष रिकॉर्ड की गणितीय अखंडता और अपरिवर्तनीय इतिहास साबित करता है।",
    guideValidNotMeansQ: "VALID परिणाम क्या साबित नहीं करता है?",
    guideValidNotMeansA: "यह दस्तावेज़ के तथ्यात्मक सत्य, कानूनी स्वामित्व या आधिकारिक सरकारी प्रमाणन को साबित नहीं करता है।",
    auditorBadge: "स्वतंत्र निगरानी कंसोल",
    auditorTitle: "ऑडिटर डैशबोर्ड",
    auditorSub:
      "सिस्टम स्वास्थ्य, Merkle Root, Ed25519 कुंजी फ़िंगरप्रिंट, Witness रसीद, RFC 9162 संगति और ऑडिट अलर्ट की जांच करें।",
    systemHealthTitle: "सिस्टम स्वास्थ्य और विश्वसनीयता",
    refreshBtn: "टेलीमेट्री रीफ़्रेश करें",
    syncCheckpointBtn: "Witness चेकपॉइंट सिंक करें",
    retryQueueBtn: "लंबित कतार पुनः प्रयास करें",
    auditorSyncingBtn: "चेकपॉइंट सिंक हो रहा है...",
    auditorIssueSyncBtn: "चेकपॉइंट जारी और सिंक करें",
    auditorRetryingBtn: "कतार पुनः प्रयास हो रही है...",
    authorityOnlineBadge: "AUTHORITY ऑनलाइन",
    authorityUnavailableBadge: "AUTHORITY अनुपलब्ध",
    authorityApiLabel: "Authority API",
    dbConnectivityLabel: "डेटाबेस कनेक्टिविटी",
    witnessConnectivityLabel: "Witness कनेक्टिविटी",
    receiptVerificationLabel: "रसीद सत्यापन",
    totalAnchoredRecordsLabel: "कुल दर्ज रिकॉर्ड",
    activeDepartmentsLabel: "सक्रिय विभाग",
    pendingFailedQueueLabel: "लंबित / विफल कतार",
    failedCountSuffix: "विफल",
    lastSyncedPrefix: "अंतिम सिंक:",
    noDeliveriesYet: "अभी तक कोई वितरण नहीं",
    logIntegrityLabel: "लॉग अखंडता",
    authKeyFingerprintLabel: "Authority कुंजी फ़िंगरप्रिंट",
    witnessKeyFingerprintLabel: "Witness कुंजी फ़िंगरप्रिंट",
    configuredWitnessUrlLabel: "कॉन्फ़िगर किया गया Witness URL",
    witnessStatusLabel: "Witness स्थिति",
    lastWitnessVerifiedLabel: "अंतिम सफल Witness सत्यापन:",
    latestAuthCpTitle: "नवीनतम Authority चेकपॉइंट",
    latestWitnessCpTitle: "नवीनतम Witnessed चेकपॉइंट",
    treeSizeLabel: "Tree आकार:",
    timestampLabel: "समय-मुद्रा:",
    noAuthCpYet: "अभी कोई Authority चेकपॉइंट जारी नहीं हुआ है। \"चेकपॉइंट जारी और सिंक करें\" पर क्लिक करें।",
    acceptedAtLabel: "स्वीकृति समय:",
    witnessOfflineMsg:
      "Witness सेवा OFFLINE / UNREACHABLE है। Witness के पुनः सक्रिय होने तक चेकपॉइंट स्वतंत्र रूप से सत्यापित नहीं हो सकते।",
    noWitnessCpYet: "अभी तक कोई चेकपॉइंट Witness नहीं हुआ है।",
    witnessAlertsTitle: "Independent Witness अस्वीकृति अलर्ट",
    integrityAlertsTitle: "क्रिप्टोग्राफ़िक अखंडता अलर्ट",
    monitorAlertsTitle: "स्वचालित पृष्ठभूमि मॉनिटर अलर्ट",
    monitorAlertsEmpty: "कोई सहेजा गया मॉनिटर अलर्ट नहीं है।",
    monitorColTarget: "प्रभावित लक्ष्य",
    monitorColEvidence: "साक्ष्य",
    monitorColStatus: "स्थिति",
    monitorColDetectedAt: "पहचान समय",
    currentMerkleRootCardTitle: "वर्तमान Merkle Tree Root (SHA-256)",
    authEd25519PubCardTitle: "Authority Ed25519 सार्वजनिक कुंजी",
    deliveryQueueTitle: "स्थायी Witness वितरण कतार",
    queueCountPrefix: "लंबित / पुनः प्रयास / विफल:",
    colSeq: "क्रम",
    colTreeSize: "Tree आकार",
    colStatus: "स्थिति",
    colAttempts: "प्रयास",
    colLastAttempt: "अंतिम प्रयास / Witnessed",
    colLastError: "अंतिम त्रुटि",
    noQueueItems: "वितरण कतार में अभी कोई चेकपॉइंट नहीं है।",
    auditStreamTitle: "अपरिवर्तनीय ऑडिट इवेंट स्ट्रीम",
    colEvent: "इवेंट",
    colRecord: "रिकॉर्ड",
    colActor: "कर्ता",
    colDetails: "विवरण",
    colTimestamp: "समय-मुद्रा",
    noAuditEvents: "अभी तक कोई ऑडिट इवेंट दर्ज नहीं है।",
    demoMgmtTitle: "प्रदर्शन डेटा प्रबंधन (केवल गैर-उत्पादन)",
    demoMgmtDesc:
      "6 आधारभूत सिंथेटिक प्रदर्शन रिकॉर्ड पुनर्स्थापित करने से पहले सर्वर पर वर्तमान रिकॉर्ड और चेकपॉइंट का JSON बैकअप बनाता है।",
    resetDemoBtn: "डेमो डेटासेट रीसेट करें",
    resettingDemoBtn: "बैकअप और रीसेट हो रहा है...",
    confirmResetBtn: "बैकअप और रीसेट की पुष्टि करें",
    cancelBtn: "रद्द करें",
    rfcBadge: "RFC 9162 कॉम्पैक्ट संगति निरीक्षक",
    rfcTitle: "अपरिवर्तनीय Tree वृद्धि सत्यापित करें (O(log N) SUBPROOF)",
    rfcSub:
      "इतिहास को दोबारा लिखे बिना वास्तविक पारदर्शिता लॉग से किसी भी दो Tree आकारों या हस्ताक्षरित चेकपॉइंट की तुलना करें।",
    firstTreeSizeLabel: "पहला Tree आकार (M)",
    secondTreeSizeLabel: "दूसरा Tree आकार (N)",
    rfcVerifyingBtn: "सत्यापन हो रहा है...",
    rfcInspectBtn: "संगति जांचें",
    rfcTestTamperBtn: "छेड़छाड़ प्रमाण जांचें",
    signedCheckpointsAvail: "उपलब्ध हस्ताक्षरित चेकपॉइंट:",
    rfcInvalidSizesErr: "अमान्य Tree आकार: first_size <= second_size होना चाहिए।",
    adversarialCheckLabel: "प्रतिकूल जांच",
    earlierTreeLabel: "पिछला Tree",
    laterTreeLabel: "नया Tree",
    rfcSubproofNodesLabel: "RFC 9162 SUBPROOF नोड्स",
    rfcEmptyProofMsg: "खाली प्रमाण (M = 0 या M = N के लिए अपेक्षित)।",
    historyBadge: "सार्वजनिक लेज़र एक्सप्लोरर",
    historyTitle: "रिकॉर्ड इतिहास",
    historySub: "लॉग में दर्ज सभी सिंथेटिक रिकॉर्ड देखें।",
    searchPlaceholder: "शीर्षक, ID या हैश खोजें...",
    searchBtn: "खोजें",
    allCategories: "सभी श्रेणियाँ",
    noRecordsFound: "पारदर्शिता लॉग में कोई मेल खाने वाला रिकॉर्ड नहीं मिला।",
    loadingLogMsg: "पारदर्शिता लॉग लोड हो रहा है...",
    parentLabel: "मूल रिकॉर्ड:",
    issuedByPrefix: "जारीकर्ता:",
    qrCodeBtn: "QR कोड",
    verifyLinkBtn: "सत्यापित करें",
    catCertificate: "प्रमाणपत्र (Certificate)",
    catLandRecord: "भूमि रिकॉर्ड (Land Record)",
    catLicence: "लाइसेंस (Licence)",
    catRtiReply: "आरटीआई उत्तर (RTI Reply)",
    catProcurement: "सार्वजनिक खरीद (Procurement)",
    catGrant: "सार्वजनिक अनुदान (Grant)",
    aboutBadge: "प्लेटफ़ॉर्म वास्तुकला",
    aboutTitle: "भारत ट्रस्ट लॉग के बारे में",
    aboutSub: "खुले क्रिप्टोग्राफ़िक मानकों पर आधारित सरकारी अभिलेख पारदर्शिता लॉग प्रोटोटाइप।",
    aboutDisclaimerLabel: "प्रोटोटाइप अस्वीकरण:",
    aboutDisclaimerBody:
      "भारत ट्रस्ट लॉग एक तकनीकी प्रदर्शन और प्रूफ़-ऑफ़-कॉन्सेप्ट है। यह किसी भी सरकारी विभाग या वैधानिक रजिस्ट्री द्वारा आधिकारिक रूप से अनुमोदित, प्रमाणित या एकीकृत नहीं है।",
    aboutWhyTitle: "पारदर्शिता लॉग क्यों?",
    aboutWhyBody:
      "सार्वजनिक विश्वास सत्यापन योग्य अभिलेखों पर निर्भर करता है। पारंपरिक पोर्टल दस्तावेज़ों को परिवर्तनशील डेटाबेस में संग्रहीत करते हैं जहाँ चुपचाप संपादन या पिछली तारीख दर्ज करना पकड़ना कठिन होता है। भारत ट्रस्ट लॉग Certificate Transparency मॉडल अपनाता है: प्रत्येक सिंथेटिक निविदा, अनुदान, प्रमाणपत्र, भूमि रिकॉर्ड और आरटीआई उत्तर को हैश, Ed25519 हस्ताक्षरित, और बाहरी Witness चेकपॉइंटिंग के साथ SHA-256 Merkle Tree में दर्ज किया जाता है।",
    aboutPillar1Title: "मानकीकृत SHA-256 हैशिंग",
    aboutPillar1Text:
      "256-बिट SHA-256 डाइजेस्ट की गणना से पहले प्रत्येक रिकॉर्ड के फ़ील्ड को निश्चित रूप से (क्रमबद्ध कुंजियाँ, UTF-8) क्रमबद्ध किया जाता है।",
    aboutPillar2Title: "डोमेन-पृथक Merkle Tree",
    aboutPillar2Text:
      "लीव्स 0x00 उपसर्ग और आंतरिक नोड्स 0x01 उपसर्ग का उपयोग करते हैं, जिससे सेकंड-प्रीइमेज हमलों को रोका जाता है और समावेशन प्रमाण संभव होते हैं।",
    aboutPillar3Title: "स्वतंत्र Ed25519 पहचान",
    aboutPillar3Text:
      "Authority और Witness अलग Ed25519 कुंजी जोड़े रखते हैं। Authority रिकॉर्ड और चेकपॉइंट पर हस्ताक्षर करता है; Witness स्वीकृति रसीद पर।",
    aboutPillar4Title: "त्वरित QR नागरिक सत्यापन",
    aboutPillar4Text:
      "प्रत्येक दर्ज रिकॉर्ड एक PNG QR कोड उत्पन्न करता है जिसमें एक-स्कैन सत्यापन के लिए रिकॉर्ड संख्या और SHA-256 हैश होता है।",
    loginTitle: "अधिकृत अधिकारी और ऑडिटर लॉग इन",
    loginSub: "संरक्षित विभागीय कार्यों के लिए सिंथेटिक डेमो क्रेडेंशियल से लॉग इन करें।",
    usernameLabel: "उपयोगकर्ता नाम",
    passwordLabel: "पासवर्ड",
    signInBtn: "साइन इन करें",
    signedInAsLabel: "लॉग इन उपयोगकर्ता:",
    roleLabel: "भूमिका:",
    departmentLabel: "विभाग:",
    usernamePlaceholder: "जैसे officer.revenue",
  },
};

export function getMissingTranslationKeys(): { missingInHi: string[]; missingInEn: string[] } {
  const enKeys = Object.keys(DICT.en) as Array<keyof Translations>;
  const hiKeys = Object.keys(DICT.hi) as Array<keyof Translations>;
  return {
    missingInHi: enKeys.filter((k) => !DICT.hi[k] || DICT.hi[k].trim() === ""),
    missingInEn: hiKeys.filter((k) => !DICT.en[k] || DICT.en[k].trim() === ""),
  };
}
