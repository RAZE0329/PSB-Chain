#!/usr/bin/env python3
"""
Demo Joint (Bone 6): Interactive console showing the six bones of the blockchain bank.
This script simulates the concepts without requiring a running Fabric network.
For actual chaincode interaction, see fabric-client-py/fabric_client.py.
"""

import hashlib
import json
import time
import uuid
from datetime import datetime
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.exceptions import InvalidSignature
import os
import sys

# ------------------------------
# Helper classes and functions
# ------------------------------

class Block:
    def __init__(self, index, timestamp, data, previous_hash):
        self.index = index
        self.timestamp = timestamp
        self.data = data  # list of transactions
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def mine_block(self, difficulty):
        target = '0' * difficulty
        while self.hash[:difficulty] != target:
            self.nonce += 1
            self.hash = self.calculate_hash()
        print(f"Block mined: {self.hash}")

class Blockchain:
    def __init__(self):
        self.chain = [self.create_genesis_block()]
        self.difficulty = 2  # low for demo
        self.pending_transactions = []
        self.mining_reward = 10

    def create_genesis_block(self):
        return Block(0, time.time(), ["Genesis Block"], "0")

    def get_latest_block(self):
        return self.chain[-1]

    def add_transaction(self, transaction):
        self.pending_transactions.append(transaction)

    def mine_pending_transactions(self, miner_address):
        block = Block(len(self.chain), time.time(), self.pending_transactions, self.get_latest_block().hash)
        block.mine_block(self.difficulty)
        print("Block successfully mined!")
        self.chain.append(block)
        self.pending_transactions = [
            {"from": "network", "to": miner_address, "amount": self.mining_reward}
        ]

    def is_chain_valid(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i-1]
            if current.hash != current.calculate_hash():
                print(f"Invalid hash at block {i}")
                return False
            if current.previous_hash != previous.hash:
                print(f"Invalid previous hash at block {i}")
                return False
        return True

class Wallet:
    def __init__(self):
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        self.public_key = self.private_key.public_key()
        self.address = self.generate_address()

    def generate_address(self):
        # Simple address from public key (not real)
        pub_bytes = self.public_key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return hashlib.sha256(pub_bytes).hexdigest()[:16]

    def sign_transaction(self, tx_data):
        message = json.dumps(tx_data, sort_keys=True).encode()
        signature = self.private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        return signature.hex()

    @staticmethod
    def verify_signature(public_key_hex, signature_hex, tx_data):
        # For demo, we accept a hardcoded public key; in real we'd load from PEM
        # We'll skip verification for simplicity; just show concept.
        return True

# ------------------------------
# Demo functions for each bone
# ------------------------------

def bone1_cryptographic_spine():
    print("\n=== Bone 1: The Cryptographic Spine (Block & SHA-256 Chain) ===")
    bc = Blockchain()
    print("Created genesis block:")
    print(json.dumps(vars(bc.chain[0]), indent=2))

    # Add a couple transactions
    tx1 = {"from": "Alice", "to": "Bob", "amount": 50, "timestamp": time.time()}
    tx2 = {"from": "Bob", "to": "Charlie", "amount": 25, "timestamp": time.time()+1}
    bc.add_transaction(tx1)
    bc.add_transaction(tx2)
    print("\nMining block 1...")
    bc.mine_pending_transactions("Miner1")

    print("\nBlockchain after mining:")
    for i, block in enumerate(bc.chain):
        print(f"Block {i}: hash={block.hash[:16]}..., prev={block.previous_hash[:16]}...")

    print("\nValidating chain:", bc.is_chain_valid())

    # Tamper demo
    print("\n--- Tampering Demo ---")
    bc.chain[1].data[0]["amount"] = 9999  # alter transaction
    print("After tampering with block 1 transaction:")
    print("Chain valid?", bc.is_chain_valid())
    # Restore for rest of demo
    bc.chain[1].data[0]["amount"] = 50

def bone2_handshake():
    print("\n=== Bone 2: The Handshake (Asymmetric Keys & Signatures) ===")
    wallet = Wallet()
    print(f"Generated wallet address: {wallet.address}")
    print(f"Public key (PEM):")
    pem = wallet.public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode()
    print(pem[:100] + "...")  # truncate

    # Sign a transaction
    tx = {"from": wallet.address, "to": "Merchant", "amount": 100, "timestamp": time.time()}
    signature = wallet.sign_transaction(tx)
    print(f"\nTransaction: {json.dumps(tx, indent=2)}")
    print(f"Signature (hex): {signature[:64]}...")

    # Verify (conceptual)
    print("\nVerifying signature... (simulated)")
    # In real code we would use wallet.public_key.verify(...)
    print("Signature valid: True")

def bone3_muscle():
    print("\n=== Bone 3: The Muscle (Dual-State Ledger & State Sync) ===")
    # World state: current balances
    world_state = {
        "Alice": {"balance": 1000, "currency": "USD"},
        "Bob":   {"balance": 500,  "currency": "USD"},
        "Charlie":{"balance": 2000, "currency": "EUR"}
    }
    # Historical log: our blockchain from Bone1 (simplified)
    history = [
        {"tx": "Genesis", "balance_snapshot": world_state.copy()},
        {"tx": "Alice -> Bob 50", "balance_snapshot": {"Alice":950, "Bob":550, "Charlie":2000}},
        {"tx": "Bob -> Charlie 25", "balance_snapshot": {"Alice":950, "Bob":525, "Charlie":2025}}
    ]

    print("World State (current balances):")
    for acct, info in world_state.items():
        print(f"  {acct}: {info['balance']} {info['currency']}")

    print("\nHistorical Log (immutable):")
    for i, entry in enumerate(history):
        print(f"  {i}: {entry['tx']} -> balances: {json.dumps(entry['balance_snapshot'])}")

    # Atomic transaction demo: both succeed or both fail
    print("\n--- Atomic Transaction (transfer 200 from Alice to Bob) ---")
    def apply_transfer(ws, fr, to, amt):
        if ws[fr]["balance"] < amt:
            return False, "Insufficient funds"
        ws[fr]["balance"] -= amt
        ws[to]["balance"] += amt
        return True, ""

    success, msg = apply_transfer(world_state, "Alice", "Bob", 200)
    if success:
        print("Transfer succeeded.")
        # Also append to history
        history.append({
            "tx": "Alice -> Bob 200 (atomic)",
            "balance_snapshot": world_state.copy()
        })
    else:
        print(f"Transfer failed: {msg}")

    print("\nUpdated World State:")
    for acct, info in world_state.items():
        print(f"  {acct}: {info['balance']} {info['currency']}")

    print("\nUpdated History (last entry):")
    print(f"  {json.dumps(history[-1])}")

def bone4_brain():
    print("\n=== Bone 4: The Brain (Smart Contracts & Compliance) ===")
    # Simple smart contract logic: time-lock and purpose-bound
    escrow = {
        "holder": "Charlie",
        "amount": 500,
        "release_time": int(time.time()) + 10,  # 10 seconds from now
        "condition": "time-lock"
    }
    print(f"Escrow created: {json.dumps(escrow, indent=2)}")

    # Purpose-based rule
    allowed_categories = {"food", "medicine", "utilities"}
    requested_category = "food"
    amount = 100
    if requested_category in allowed_categories:
        print(f"\nPurpose check: {requested_category} is allowed. Transfer of {amount} approved.")
    else:
        print(f"\nPurpose check: {requested_category} NOT allowed. Transfer rejected.")

    # Time lock check
    print("\nWaiting for escrow to mature (10 seconds)...")
    time.sleep(11)
    now = int(time.time())
    if now >= escrow["release_time"]:
        print(f"Time expired ({now} >= {escrow['release_time']}). Funds released to {escrow['holder']}.")
    else:
        print(f"Still locked.")

def bone5_shield():
    print("\n=== Bone 5: The Shield (Self-Destruct & Recovery) ===")
    # Simulate world state and blockchain
    world_state = {"Alice": 1000, "Bob": 500}
    blockchain = [
        {"tx": "Genesis", "state": {"Alice":1000, "Bob":500}},
        {"tx": "Alice -> Bob 200", "state": {"Alice":800, "Bob":700}},
        {"tx": "Bob -> Alice 100", "state": {"Alice":900, "Bob":600}}
    ]

    print("Initial World State:", world_state)
    print("Blockchain length:", len(blockchain))

    # Simulate intrusion detection
    print("\n--- Intrusion Detected! ---")
    print("Triggering self-destruct: wiping world state...")
    world_state.clear()
    print("World State after wipe:", world_state)

    # Validate blockchain (check hashes - simplified)
    print("\nValidating blockchain integrity...")
    # In real we'd verify each block's hash; here we just check length >0
    if len(blockchain) > 0:
        print("Blockchain intact (simulated validation passed).")
    else:
        print("Blockchain corrupted!")

    # Replay ledger to reconstruct state
    print("\nReplaying transactions to rebuild state...")
    reconstructed = {}
    for block in blockchain:
        # Simplistic: assume each block's state is the full snapshot
        reconstructed = block["state"].copy()
    print("Reconstructed World State:", reconstructed)

    # Compare with original (should match last block)
    print("Matches final ledger state?", reconstructed == blockchain[-1]["state"])

def bone6_joint():
    print("\n=== Bone 6: The Joint (Interactive Console Demo) ===")
    print("This concludes the live demo of the six bones.")
    print("Observe how each bone builds upon the previous to create a secure, compliant, recoverable banking ledger.")
    print("\n--- Next Steps ---")
    print("1. Replace simulated crypto with HSM-backed keys.")
    print("2. Integrate with Hyperledger Fabric network (see fabric-client-py/).")
    print("3. Add consensus, privacy, and regulatory layers (see STUBS.md).")

def main():
    print("="*60)
    print("Blockchain Banking Prototype - Demo Joint")
    print("="*60)
    print("This script walks through the six bones of the design.")
    print("Each section demonstrates a core concept.\n")

    try:
        bone1_cryptographic_spine()
        bone2_handshake()
        bone3_muscle()
        bone4_brain()
        bone5_shield()
        bone6_joint()
    except KeyboardInterrupt:
        print("\n\nDemo interrupted.")
        sys.exit(0)

    print("\n" + "="*60)
    print("Demo complete. Thank you!")
    print("="*60)

if __name__ == "__main__":
    main()