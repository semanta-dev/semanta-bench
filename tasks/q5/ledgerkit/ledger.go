package ledgerkit

import (
	"sync"
	"time"
)

// Entry is one posting against an account.
type Entry struct {
	ID        string
	AccountID string
	Delta     Money
	At        time.Time
	Memo      string
}

// Account is a named balance holder.
type Account struct {
	ID       string
	Owner    string
	Currency string
}

// Ledger records entries and keeps running balances.
type Ledger struct {
	mu       sync.Mutex
	balances map[string]int64
	entries  []Entry
}

// NewLedger returns an empty ledger.
func NewLedger() *Ledger { return &Ledger{balances: map[string]int64{}} }

// Post records e and updates the balance of its account.
func (l *Ledger) Post(e Entry) error {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.balances[e.AccountID] += e.Delta.Amount
	l.entries = append(l.entries, e)
	return nil
}

// Balance returns the current balance of an account.
func (l *Ledger) Balance(accountID string) int64 {
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.balances[accountID]
}

// Mismatch describes an entry that exists on one side only or differs between two sides.
type Mismatch struct {
	EntryID string
	Reason  string
}

// Reconcile compares two sets of entries by ID and reports every difference.
func Reconcile(ours, theirs []Entry) []Mismatch {
	seen := map[string]Entry{}
	for _, e := range theirs {
		seen[e.ID] = e
	}
	var out []Mismatch
	for _, e := range ours {
		t, ok := seen[e.ID]
		switch {
		case !ok:
			out = append(out, Mismatch{EntryID: e.ID, Reason: "missing on their side"})
		case t.Delta != e.Delta:
			out = append(out, Mismatch{EntryID: e.ID, Reason: "amount differs"})
		}
		delete(seen, e.ID)
	}
	for id := range seen {
		out = append(out, Mismatch{EntryID: id, Reason: "missing on our side"})
	}
	return out
}
