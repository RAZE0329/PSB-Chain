# Blockchain Banking Prototype (Solo Developer)

A runnable prototype demonstrating the core concepts of a blockchain-based banking system, designed for educational purposes only.

## ⚠️ Disclaimer
**This prototype is NOT suitable for production, real funds, or regulatory compliance.**  
It uses software-based keys, simulated consensus, and simplified cryptography.  
Replace all cryptographic and key management components with your organization's hardened implementations before any production consideration.

## Features Demonstrated
- **Bone 1**: Cryptographic Spine (SHA-256 chaining, validation loop)
- **Bone 2**: Handshake (RSA signatures, non-repudiation demo)
- **Bone 3**: Muscle (Dual-state ledger: World State + Historical Log)
- **Bone 4**: Brain (Smart contracts: time-lock escrow, purpose-bound money)
- **Bone 5**: Shield (Self-destruct & state replay recovery)
- **Bone 6**: Joint (Console UI demo lifecycle)
- **Stubbed Enhancements**: Consensus, privacy, regulatory, quantum shielding, etc. (see `STUBS.md`)

## Tech Stack
- **Framework**: Hyperledger Fabric v2.5 (docker-compose)
- **Smart Contract**: Go
- **World State**: CouchDB
- **Consensus**: Solo/Raft simulation (for demo)
- **Demo Language**: Python (for UI & simulation scripts)
- **Key Demo**: Python `cryptography` + `rsa` (software only)

## Quick Start
```bash
# 1. Clone this repo
git clone <your-repo-url>
cd blockchain-bank-prototype

# 2. Make scripts executable
chmod +x setup.sh network.sh

# 3. Set up Fabric crypto material and images
./setup.sh   # May take 5-10 minutes (downloads images, generates crypto)

# 4. Start the network
./network.sh up   # Brings up 2-org Fabric network with channel

# 5. Run the demo UI
python demo_joint.py

# 6. Test disaster recovery
python shield_simulator.py

# 7. Stop and clean up
./network.sh down
```

## File Overview
```
blockchain-bank-prototype/
├── README.md             # This file
├── setup.sh              # Installs deps, generates crypto material
├── network.sh            # Brings up/down Fabric network
├── docker-compose.yml    # Fabric network definition
├── crypto-config/        # Generated MSPs, TLS certs (by setup.sh)
├── channel-artifacts/    # Genesis block, channel tx (by setup.sh)
├── chaincode/
│   └── go/
│       └── bank_contract.go  # Fabric chaincode (Go)
├── demo_joint.py         # Console UI showing Bones 1-6
├── shield_simulator.py   # Self-destruct & recovery simulation
├── fabric-client-py/
│   └── fabric_client.py  # Simple Python SDK wrapper (stub)
├── STUBS.md              # What needs expert review before prod
└── .gitignore
```

## Next Steps for Production
See `STUBS.md` for a detailed list of components requiring expert review (cryptography, key management, consensus tuning, formal verification, regulatory mapping, etc.).

## License
MIT