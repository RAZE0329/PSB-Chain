#!/usr/bin/env python3
"""
Shield Simulator (Bone 5): Demonstrates self-destruct and state recovery
from an immutable blockchain ledger.
"""

import json
import os
import shutil
import hashlib
import time
from pathlib import Path

DATA_DIR = os.path.join(os.path.dirname(__file__), "shield_data")
STATE_FILE = os.path.join(DATA_DIR, "world_state.json")
LEDGER_FILE = os.path.join(DATA_DIR, "blockchain_ledger.json")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")

def ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)

def init_demo():
    """Initialize sample state and ledger."""
    if os.path.exists(STATE_FILE):
        print("Demo data already exists. Resetting...")
        shutil.rmtree(DATA_DIR)
        ensure_dirs()
    else:
        ensure_dirs()

    # Initial world state
    state = {
        "accounts": {
            "alice": {"balance": 1000, "currency": "USD"},
            "bob":   {"balance": 500,  "currency": "USD"},
            "charlie":{"balance": 2000, "currency": "EUR"}
        },
        "last_updated": int(time.time())
    }
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)

    # Initial ledger (genesis block)
    genesis = {
        "index": 0,
        "timestamp": time.time(),
        "transactions": ["Genesis block"],
        "previous_hash": "0",
        "state_hash": hash_state(state)
    }
    ledger = [genesis]
    with open(LEDGER_FILE, 'w') as f:
        json.dump(ledger, f, indent=2)

    print(f"Initialized demo data in {DATA_DIR}")
    print(f"  - {STATE_FILE}")
    print(f"  - {LEDGER_FILE}")

def hash_state(state):
    """Compute SHA-256 hash of the state JSON (sorted keys)."""
    state_str = json.dumps(state, sort_keys=True)
    return hashlib.sha256(state_str.encode()).hexdigest()

def add_transaction(tx):
    """Add a transaction to the ledger and update state."""
    # Load state
    with open(STATE_FILE, 'r') as f:
        state = json.load(f)
    # Load ledger
    with open(LEDGER_FILE, 'r') as f:
        ledger = json.load(f)

    # Apply transaction (simple transfer)
    if tx.get("type") == "transfer":
        frm = tx["from"]
        to = tx["to"]
        amt = tx["amount"]
        if state["accounts"].get(frm, {}).get("balance", 0) >= amt:
            state["accounts"][frm]["balance"] -= amt
            state["accounts"][to]["balance"] = state["accounts"].get(to, {"balance":0})["balance"] + amt
            state["accounts"][frm]["last_updated"] = int(time.time())
            state["accounts"][to]["last_updated"] = int(time.time())
            state["last_updated"] = int(time.time())
        else:
            raise ValueError("Insufficient funds")
    else:
        raise ValueError("Unsupported transaction type")

    # Save updated state
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)

    # Create new block
    prev_block = ledger[-1]
    new_block = {
        "index": len(ledger),
        "timestamp": time.time(),
        "transactions": [tx],
        "previous_hash": compute_block_hash(prev_block),
        "state_hash": hash_state(state)
    }
    ledger.append(new_block)

    with open(LEDGER_FILE, 'w') as f:
        json.dump(ledger, f, indent=2)

    print(f"Added transaction {tx['type']} {tx.get('amount','')} from {tx.get('from','')} to {tx.get('to','')}")

def compute_block_hash(block):
    """Compute hash of a block (excluding its own hash field)."""
    block_copy = block.copy()
    block_copy.pop('hash', None)
    block_str = json.dumps(block_copy, sort_keys=True)
    return hashlib.sha256(block_str.encode()).hexdigest()

def verify_ledger():
    """Verify ledger integrity and state consistency."""
    print("\nVerifying ledger integrity...")
    with open(LEDGER_FILE, 'r') as f:
        ledger = json.load(f)
    with open(STATE_FILE, 'r') as f:
        state = json.load(f)

    error = False
    for i, block in enumerate(ledger):
        # Check hash link
        if i > 0:
            expected_prev_hash = compute_block_hash(ledger[i-1])
            if block["previous_hash"] != expected_prev_hash:
                print(f"  ERROR: Block {i} previous hash mismatch")
                error = True
        # Recompute state hash from applying transactions up to this block
        # For simplicity, we just check that the stored state_hash matches the hash of the current state
        # (In a real system we would replay transactions to derive state.)
        if i == len(ledger)-1:
            # Latest block: state_hash should match current state
            computed = hash_state(state)
            if block["state_hash"] != computed:
                print(f"  ERROR: Final state hash mismatch")
                print(f"    Expected: {computed}")
                print(f"    Got:      {block['state_hash']}")
                error = True
    if not error:
        print("  Ledger and state are consistent.")
    return not error

def self_destruct():
    """Simulate self-destruct: wipe the state file."""
    print("\n--- SELF-DESTRUCT TRIGGERED ---")
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)
        print(f"Removed {STATE_FILE}")
    else:
        print("State file already missing.")
    print("System is now offline (no world state).")

def recover_from_ledger():
    """Reconstruct state by replaying the ledger."""
    print("\n--- RECOVERY FROM LEDGER ---")
    if not os.path.exists(LEDGER_FILE):
        print("Ledger missing! Cannot recover.")
        return False
    with open(LEDGER_FILE, 'r') as f:
        ledger = json.load(f)

    # Start with empty state
    state = {"accounts": {}, "last_updated": 0}
    # Genesis block has no transactions
    for block in ledger:
        for tx in block["transactions"]:
            if isinstance(tx, dict) and tx.get("type") == "transfer":
                frm = tx["from"]
                to = tx["to"]
                amt = tx["amount"]
                # Ensure accounts exist
                if frm not in state["accounts"]:
                    state["accounts"][frm] = {"balance":0, "currency":"USD", "last_updated":0}
                if to not in state["accounts"]:
                    state["accounts"][to] = {"balance":0, "currency":"USD", "last_updated":0}
                # Apply
                if state["accounts"][frm]["balance"] >= amt:
                    state["accounts"][frm]["balance"] -= amt
                    state["accounts"][to]["balance"] += amt
                    state["accounts"][frm]["last_updated"] = int(block["timestamp"])
                    state["accounts"][to]["last_updated"] = int(block["timestamp"])
                else:
                    print(f"  WARNING: Insufficient funds for {frm} -> {to} {amt} at block {block['index']}")
            # Other tx types ignored for demo
    # Update overall last_updated
    if ledger:
        state["last_updated"] = int(ledger[-1]["timestamp"])

    # Write recovered state
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)
    print(f"Recovered state written to {STATE_FILE}")
    print("Recovered accounts:")
    for acc, data in state["accounts"].items():
        print(f"  {acc}: {data['balance']} {data['currency']}")
    return True

def backup_ledger():
    """Create a timestamped backup of the ledger."""
    if not os.path.exists(LEDGER_FILE):
        print("No ledger to backup.")
        return
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_file = os.path.join(BACKUP_DIR, f"ledger_backup_{timestamp}.json")
    shutil.copy2(LEDGER_FILE, backup_file)
    print(f"Ledger backed up to {backup_file}")

def menu():
    print("\n=== Shield Simulator Menu ===")
    print("1. Initialize demo data")
    print("2. Show current state")
    print("3. Add sample transaction")
    print("4. Verify ledger integrity")
    print("5. Backup ledger")
    print("6. Simulate self-destruct (wipe state)")
    print("7. Recover state from ledger")
    print("0. Exit")
    choice = input("Select option: ").strip()
    return choice

def main():
    while True:
        choice = menu()
        if choice == "0":
            break
        elif choice == "1":
            init_demo()
        elif choice == "2":
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, 'r') as f:
                    state = json.load(f)
                print("\nCurrent State:")
                print(json.dumps(state, indent=2))
            else:
                print("State file not found. Initialize demo first.")
        elif choice == "3":
            if not os.path.exists(STATE_FILE):
                print("Initialize demo first.")
                continue
            # Add a simple transfer
            tx = {
                "type": "transfer",
                "from": "alice",
                "to": "bob",
                "amount": 150,
                "timestamp": time.time()
            }
            try:
                add_transaction(tx)
            except Exception as e:
                print(f"Error: {e}")
        elif choice == "4":
            verify_ledger()
        elif choice == "5":
            backup_ledger()
        elif choice == "6":
            self_destruct()
        elif choice == "7":
            recover_from_ledger()
        else:
            print("Invalid option.")

if __name__ == "__main__":
    # Ensure data dir exists on startup
    ensure_dirs()
    print("Shield Simulator - Bone 5 Demo")
    print("Demonstrates self-destruct and ledger-based recovery.")
    print("NOTE: This is a simplified simulation for educational purposes.")
    main()