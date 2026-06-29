package main

import (
	"encoding/json"
	"fmt"
	"strings"
	"time"

	"github.com/hyperledger/fabric-contract-api-go/contractapi"
)

// SmartContract provides functions for managing a bank account
type SmartContract struct {
	contractapi.Contract
}

// Account details
type Account struct {
	ID            string `json:"id"`
	Owner         string `json:"owner"`
	Balance       int    `json:"balance"`
	Currency      string `json:"currency"`
	CreationTime  int64  `json:"creationtime"`
	Status        string `json:"status"` // active, frozen, closed
	KYCVerified   bool   `json:"kycverified"`
	IsOver18      bool   `json:"isOver18"` // ZKP verified flag
	LastUpdated   int64  `json:"lastupdated"`
}

// Transaction record stored in the ledger (for demo)
type Transaction struct {
	TxID        string `json:"txid"`
	From        string `json:"from"`
	To          string `json:"to"`
	Amount      int    `json:"amount"`
	Timestamp   int64  `json:"timestamp"`
	Description string `json:"description"`
}

// AuditEvent represents a global action record
type AuditEvent struct {
	EventID       string `json:"eventId"`
	Timestamp     int64  `json:"timestamp"`
	ActionType    string `json:"actionType"`
	TargetAccount string `json:"targetAccount"`
	Details       string `json:"details"`
}

// recordAudit is a helper to write an audit log
func recordAudit(ctx contractapi.TransactionContextInterface, actionType, targetAccount, details string) error {
	timestamp, err := ctx.GetStub().GetTxTimestamp()
	var timeSecs int64
	if err == nil {
		timeSecs = timestamp.Seconds
	} else {
		timeSecs = time.Now().Unix()
	}
	
	txId := ctx.GetStub().GetTxID()
	eventId := fmt.Sprintf("audit_%d_%s", timeSecs, txId)
	
	event := AuditEvent{
		EventID:       eventId,
		Timestamp:     timeSecs,
		ActionType:    actionType,
		TargetAccount: targetAccount,
		Details:       details,
	}
	
	eventJSON, _ := json.Marshal(event)
	return ctx.GetStub().PutState(eventId, eventJSON)
}


// InitLedger creates a few sample accounts
func (s *SmartContract) InitLedger(ctx contractapi.TransactionContextInterface) error {
	accounts := []Account{
		{ID: "acc1", Owner: "Alice", Balance: 1000, Currency: "USD", CreationTime: time.Now().Unix(), Status: "active", KYCVerified: true, IsOver18: true, LastUpdated: time.Now().Unix()},
		{ID: "acc2", Owner: "Bob", Balance: 500, Currency: "USD", CreationTime: time.Now().Unix(), Status: "active", KYCVerified: true, IsOver18: true, LastUpdated: time.Now().Unix()},
		{ID: "acc3", Owner: "Charlie", Balance: 2000, Currency: "EUR", CreationTime: time.Now().Unix(), Status: "active", KYCVerified: false, IsOver18: true, LastUpdated: time.Now().Unix()},
	}

	for _, account := range accounts {
		accountJSON, err := json.Marshal(account)
		if err != nil {
			return err
		}

		err = ctx.GetStub().PutState(account.ID, accountJSON)
		if err != nil {
			return fmt.Errorf("failed to put account %s: %v", account.ID, err)
		}
	}
	return nil
}

// AccountPII stores sensitive private data
type AccountPII struct {
	Owner    string `json:"owner"`
	DOB      string `json:"dob"`
	IDNumber string `json:"idNumber"`
}

// CreateAccount creates a new account using Private Data for PII
func (s *SmartContract) CreateAccount(ctx contractapi.TransactionContextInterface, id string, initialBalance int, currency string) error {
	exists, err := s.AccountExists(ctx, id)
	if err != nil {
		return err
	}
	if exists {
		return fmt.Errorf("account %s already exists", id)
	}

	// Get transient data for PII
	transientMap, err := ctx.GetStub().GetTransient()
	if err != nil {
		return fmt.Errorf("error getting transient: %v", err)
	}

	piiBytes, ok := transientMap["pii"]
	if !ok {
		return fmt.Errorf("pii must be provided in the transient map")
	}

	var pii AccountPII
	err = json.Unmarshal(piiBytes, &pii)
	if err != nil {
		return fmt.Errorf("failed to unmarshal pii transient data: %v", err)
	}

	// ZKP Simulation: Cryptographically verify DOB is > 18 years ago without storing it
	isOver18 := false
	if pii.DOB != "" {
		dobTime, err := time.Parse("2006-01-02", pii.DOB)
		if err == nil {
			age := time.Since(dobTime).Hours() / 24 / 365
			if age >= 18 {
				isOver18 = true
			}
		}
	}
	
	if !isOver18 {
		return fmt.Errorf("applicant must be 18 years or older to create an account")
	}
	
	// Drop the DOB from the PII so it is never stored anywhere, not even in the private collection!
	pii.DOB = "VERIFIED_ZKP_REDACTED"
	redactedPIIBytes, _ := json.Marshal(pii)

	// Create main public account record
	account := Account{
		ID:           id,
		Owner:        "HIDDEN_PII", // Placeholder on public ledger
		Balance:      initialBalance,
		Currency:     currency,
		CreationTime: time.Now().Unix(),
		Status:       "active",
		KYCVerified:  false,
		IsOver18:     isOver18,
		LastUpdated:  time.Now().Unix(),
	}

	accountJSON, err := json.Marshal(account)
	if err != nil {
		return err
	}

	// Save to public ledger
	err = ctx.GetStub().PutState(id, accountJSON)
	if err != nil {
		return fmt.Errorf("failed to put public state: %v", err)
	}

	// Save PII to private data collection "collectionPII"
	err = ctx.GetStub().PutPrivateData("collectionPII", id, redactedPIIBytes)
	if err != nil {
		return fmt.Errorf("failed to put private state: %v", err)
	}

	recordAudit(ctx, "CREATE_ACCOUNT", id, fmt.Sprintf("Created account with %d %s", initialBalance, currency))

	return nil
}

// GetAccount returns the account stored in the world state with given id
func (s *SmartContract) GetAccount(ctx contractapi.TransactionContextInterface, id string) (*Account, error) {
	data, err := ctx.GetStub().GetState(id)
	if err != nil {
		return nil, fmt.Errorf("failed to read from world state: %v", err)
	}
	if data == nil {
		return nil, fmt.Errorf("account %s does not exist", id)
	}

	var account Account
	err = json.Unmarshal(data, &account)
	if err != nil {
		return nil, err
	}

	// ABAC: Only Org1MSP (Regulator) is allowed to fetch the unredacted Owner name from PDC.
	mspID, err := ctx.GetClientIdentity().GetMSPID()
	if err == nil && mspID == "Org1MSP" {
		piiData, err := ctx.GetStub().GetPrivateData("collectionPII", id)
		if err == nil && piiData != nil {
			var pii AccountPII
			if err := json.Unmarshal(piiData, &pii); err == nil {
				account.Owner = pii.Owner
			}
		}
	} else {
		// For Org2 or others, keep it redacted
		account.Owner = "ABAC_REDACTED"
	}

	return &account, nil
}

// AccountExists returns true when account with given ID exists in world state
func (s *SmartContract) AccountExists(ctx contractapi.TransactionContextInterface, id string) (bool, error) {
	data, err := ctx.GetStub().GetState(id)
	if err != nil {
		return false, fmt.Errorf("failed to read from world state: %v", err)
	}
	return data != nil, nil
}

// Transfer moves funds between accounts
func (s *SmartContract) Transfer(ctx contractapi.TransactionContextInterface, from string, to string, amount int) error {
	if amount <= 0 {
		return fmt.Errorf("transfer amount must be positive")
	}

	fromAccount, err := s.GetAccount(ctx, from)
	if err != nil {
		return err
	}
	toAccount, err := s.GetAccount(ctx, to)
	if err != nil {
		return err
	}

	if fromAccount.Status == "frozen" {
		return fmt.Errorf("sender account %s is frozen and cannot initiate transfers", from)
	}
	if toAccount.Status == "frozen" {
		return fmt.Errorf("recipient account %s is frozen and cannot receive transfers", to)
	}

	// Check sufficient balance
	if fromAccount.Balance < amount {
		return fmt.Errorf("account %s has insufficient balance: %d < %d", from, fromAccount.Balance, amount)
	}

	// Update balances
	fromAccount.Balance -= amount
	toAccount.Balance += amount
	fromAccount.LastUpdated = time.Now().Unix()
	toAccount.LastUpdated = time.Now().Unix()

	fromAccountJSON, err := json.Marshal(fromAccount)
	if err != nil {
		return err
	}
	toAccountJSON, err := json.Marshal(toAccount)
	if err != nil {
		return err
	}

	err = ctx.GetStub().PutState(from, fromAccountJSON)
	if err != nil {
		return err
	}
	err = ctx.GetStub().PutState(to, toAccountJSON)
	if err != nil {
		return err
	}

	// Record transaction (optional)
	tx := Transaction{
		TxID:        ctx.GetStub().GetTxID(),
		From:        from,
		To:          to,
		Amount:      amount,
		Timestamp:   time.Now().Unix(),
		Description: "Fund transfer",
	}
	txJSON, err := json.Marshal(tx)
	if err != nil {
		return err
	}
	// Store transaction as a separate key (prefix tx_)
	txKey := "tx_" + ctx.GetStub().GetTxID()
	err = ctx.GetStub().PutState(txKey, txJSON)
	
	if err == nil {
		recordAudit(ctx, "TRANSFER", from, fmt.Sprintf("Transferred %d to %s", amount, to))
	}
	
	return err
}

// GetBalance returns the balance of the given account
func (s *SmartContract) GetBalance(ctx contractapi.TransactionContextInterface, id string) (int, error) {
	account, err := s.GetAccount(ctx, id)
	if err != nil {
		return -1, err
	}
	return account.Balance, nil
}

// TimeLockEscrow releases funds after a timestamp
// Args: recipient, releaseTimestamp (unix)
func (s *SmartContract) TimeLockEscrow(ctx contractapi.TransactionContextInterface, recipient string, releaseTimestamp int64) error {
	// For demo, we just check current time and allow release if time passed
	now := time.Now().Unix()
	if now < releaseTimestamp {
		return fmt.Errorf("funds locked until %d", releaseTimestamp)
	}
	// In a real escrow, we would hold funds in a escrow account; here we just allow a transfer from an escrow account
	// We'll assume there is an escrow account "escrow_" + recipient
	escrowID := "escrow_" + recipient
	escrowAcc, err := s.GetAccount(ctx, escrowID)
	if err != nil {
		return err
	}
	if escrowAcc.Balance <= 0 {
		return fmt.Errorf("no funds in escrow")
	}
	// Transfer escrow balance to recipient
	return s.Transfer(ctx, escrowID, recipient, escrowAcc.Balance)
}

// PurposeBoundTransfer allows transfer only if merchant category matches allowed list
// Args: sender, recipient, amount, merchantCategory
func (s *SmartContract) PurposeBoundTransfer(ctx contractapi.TransactionContextInterface, sender string, recipient string, amount int, merchantCategory string) error {
	// Allowed categories for this demo
	allowed := map[string]bool{"groceries": true, "utilities": true, "healthcare": true}
	if !allowed[merchantCategory] {
		return fmt.Errorf("merchant category %s not allowed for purpose-bound transfer", merchantCategory)
	}
	return s.Transfer(ctx, sender, recipient, amount)
}

// FreezeAccount sets account status to frozen
func (s *SmartContract) FreezeAccount(ctx contractapi.TransactionContextInterface, id string) error {
	account, err := s.GetAccount(ctx, id)
	if err != nil {
		return err
	}
	account.Status = "frozen"
	account.LastUpdated = time.Now().Unix()
	accountJSON, err := json.Marshal(account)
	if err != nil {
		return err
	}
	err = ctx.GetStub().PutState(id, accountJSON)
	if err == nil {
		recordAudit(ctx, "FREEZE_ACCOUNT", id, "Account status changed to frozen")
	}
	return err
}

// UnfreezeAccount sets account status to active
func (s *SmartContract) UnfreezeAccount(ctx contractapi.TransactionContextInterface, id string) error {
	account, err := s.GetAccount(ctx, id)
	if err != nil {
		return err
	}
	account.Status = "active"
	account.LastUpdated = time.Now().Unix()
	accountJSON, err := json.Marshal(account)
	if err != nil {
		return err
	}
	err = ctx.GetStub().PutState(id, accountJSON)
	if err == nil {
		recordAudit(ctx, "UNFREEZE_ACCOUNT", id, "Account status changed to active")
	}
	return err
}

// DeleteAccount permanently deletes an account from the state
func (s *SmartContract) DeleteAccount(ctx contractapi.TransactionContextInterface, id string) error {
	exists, err := s.AccountExists(ctx, id)
	if err != nil {
		return err
	}
	if !exists {
		return fmt.Errorf("the account %s does not exist", id)
	}

	err = ctx.GetStub().DelState(id)
	if err != nil {
		return fmt.Errorf("failed to delete state: %v", err)
	}

	// Also delete private data
	ctx.GetStub().DelPrivateData("collectionPII", id)

	recordAudit(ctx, "DELETE_ACCOUNT", id, "Account permanently deleted from ledger")
	return nil
}

// UpdateKYC updates the KYC status of an account
func (s *SmartContract) UpdateKYC(ctx contractapi.TransactionContextInterface, id string, kycVerified bool) error {
	account, err := s.GetAccount(ctx, id)
	if err != nil {
		return err
	}
	account.KYCVerified = kycVerified
	account.LastUpdated = time.Now().Unix()
	accountJSON, err := json.Marshal(account)
	if err != nil {
		return err
	}
	err = ctx.GetStub().PutState(id, accountJSON)
	
	if err == nil {
		recordAudit(ctx, "UPDATE_KYC", id, fmt.Sprintf("Set KYC verified to %v", kycVerified))
	}
	
	return err
}

// GetAccountHistory returns the chain of values for an account (demo)
func (s *SmartContract) GetAccountHistory(ctx contractapi.TransactionContextInterface, id string) (string, error) {
	resultsIterator, err := ctx.GetStub().GetHistoryForKey(id)
	if err != nil {
		return "", fmt.Errorf("failed to get history for key %s: %v", id, err)
	}
	defer resultsIterator.Close()

	var records []string
	for resultsIterator.HasNext() {
		response, err := resultsIterator.Next()
		if err != nil {
			return "", err
		}
		records = append(records, fmt.Sprintf("%s: %v", response.TxId, string(response.Value)))
	}
	return fmt.Sprintf("[%s]", strings.Join(records, ", ")), nil
}

// GetAllAuditEvents returns all audit records
func (s *SmartContract) GetAllAuditEvents(ctx contractapi.TransactionContextInterface) ([]AuditEvent, error) {
	resultsIterator, err := ctx.GetStub().GetStateByRange("audit_", "audit_~")
	if err != nil {
		return nil, err
	}
	defer resultsIterator.Close()

	var events []AuditEvent
	for resultsIterator.HasNext() {
		queryResponse, err := resultsIterator.Next()
		if err != nil {
			return nil, err
		}

		var event AuditEvent
		err = json.Unmarshal(queryResponse.Value, &event)
		if err != nil {
			return nil, err
		}
		events = append(events, event)
	}

	return events, nil
}

func main() {
	chaincode, err := contractapi.NewChaincode(new(SmartContract))
	if err != nil {
		fmt.Printf("Error creating bank chaincode: %v", err)
		return
	}

	if err = chaincode.Start(); err != nil {
		fmt.Printf("Error starting bank chaincode: %v", err)
	}
}