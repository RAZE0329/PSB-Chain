# Stubs and Placeholders Requiring Expert Review

This file lists all components in the prototype that are **simulated, simplified, or insecure** and **must be replaced or audited by subject‑matter experts** before any production use.

## 1. Cryptography & Key Management
- **Software RSA keys** (`cryptography` library, private keys stored in plain files).  
  → **Replace** with HSM‑backed keys (AWS CloudHSM, Thales Luna) via PKCS#11.
- **No side‑channel resistance** (constant‑time implementations not guaranteed).  
  → **Require** cryptographic audit for any custom crypto.
- **Quantum‑resistant placeholders** only (OQS stubs).  
  → **Integrate** NIST‑PQC algorithms (Kyber, Dilithium) after expert review.
- **No key rotation, backup, or destruction ceremonies**.  
  → **Design** key lifecycle with HSM and Shamir secret sharing for recovery.

## 2. Consensus
- **Single‑node Raft simulation** (no real ordering service).  
  → **Deploy** a multi‑node Raft or Kafka‑based ordering service with ≥4 geographically distributed validators.
- **No performance tuning** (batch size, timeout, batch timeout).  
  → **Engage** a distributed‑systems engineer to set production‑grade parameters.
- **No Byzantine fault tolerance** (only crash‑fault tolerant).  
  → **If BFT needed**, evaluate protocols like SBFT or HoneyBadgerBFT.

## 3. Privacy & Confidentiality
- **No real privacy** – transaction amounts and parties are visible to all peers.  
  → **Implement** Hyperledger Fabric Private Data Collections for org‑specific data.
- **No zero‑knowledge proofs** – only stub comments.  
  → **Integrate** zk‑SNARKs/STARKs (e.g., Aztec, StarkWare) for confidential transactions and selective disclosure.
- **GDPR “right to be forgotten” only mocked**.  
  → **Design** off‑chain personal data store with on‑chain hashes; implement token‑based deletion.

## 4. Smart Contracts
- **No formal verification** – only inline comments about invariants.  
  → **Subject** chaincode to formal verification (Coq, Isabelle, or Certora) and extensive fuzzing (AFL++).
- **Upgradeability only noted** – no proxy pattern implemented.  
  → **Adopt** the FabContract or proxy upgrade pattern with governance approval.
- **No fee market or spam protection**.  
  → **Add** chaincode‑based gas metering or use Fabric’s endorsement policies with penalties.

## 5. Regulatory & Compliance
- **AML/KYC stubs** (simple CSV logging).  
  → **Connect** to real‑time screening services (World‑Check, Refinitiv) and automate SAR generation.
- **OFAC check only against hardcoded list**.  
  → **Integrate** with dynamic sanctions lists and screening APIs.
- **Basel III capital calculation only dummy**.  
  → **Implement** proper risk‑weighted asset calculations per jurisdiction.
- **No audit‑ready reporting** (no XBRL/JSON schemas).  
  → **Design** standardized reports for regulators.

## 6. Identity & Access Management
- **Hard‑coded roles** in demo (teller, auditor, admin).  
  → **Deploy** an external IdP (LDAP, Active Directory, OIDC) and map to Fab‑CA.
- **No attribute‑based access control (ABAC)**.  
  → **Use** Fabric’s transient data and chaincode‑level ACLs for fine‑grained permissions.

## 7. Operational & Observability
- **Logging only to stdout/file** (no structured format for SIEM).  
  → **Adopt** JSON logging compatible with ELK/Splunk; add correlation IDs.
- **Metrics only mocked** (no real Prometheus endpoints).  
  → **Expose** Prometheus endpoints from Fabric peer/orderer and custom exporters.
- **No alerting thresholds**.  
  → **Define** alerts for chaincode errors, endorsement failures, block lag, etc.

## 8. Network & Deployment
- **Docker‑compose only** (single‑host).  
  → **Move** to Kubernetes with Helm charts, pod security policies, and network policies.
- **No TLS between services** (mutual TLS only for Fabric).  
  → **Enable** mTLS for all inter‑service communication and enforce cipher suites.
- **No resource limits** (CPU/memory).  
  → **Set** appropriate requests/limits to avoid noisy‑neighbor problems.

## 9. User Experience (Frontend)
- **Console UI only** – no web/mobile client.  
  → **Build** React/Vue/Angular app that talks to backend SDK (see fabric-client-py/).
- **No biometrics or hardware wallet integration**.  
  → **Integrate** with device Secure Enclave / TPM for key signing.

## 10. Testing & CI/CD
- **Basic unit tests only** (no integration or performance tests).  
  → **Establish** CI pipeline with linting, unit, integration, chaos, and penetration testing.
- **No binary signing or SBOM**.  
  → **Generate** Software Bill of Materials (CycloneDX) and sign containers.

## How to Use This File
1. Review each section with the relevant expert (crypto, consensus, law, etc.).
2. Replace the stub implementations with production‑grade components.
3. Update this checklist as items are completed.
4. Sign off only when all items have been addressed and attested.

---
*Remember: A prototype is a learning tool, not a production system.  
Treat every stub as a potential single point of failure or compliance gap.*