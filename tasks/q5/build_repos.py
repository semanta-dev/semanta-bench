#!/usr/bin/env python3
"""Write the four fictional Go repositories used by Q5 into a directory: python3 build_repos.py <outdir>.
One library (ledgerkit) and three services that import it. Written from this file so the ground truth is reproducible."""
import os, sys, textwrap

OUT = sys.argv[1]

def w(path, body):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w").write(textwrap.dedent(body).lstrip("\n"))

M = "example.com/acme/"

# ---------------- ledgerkit (library)
w("ledgerkit/go.mod", f"module {M}ledgerkit\n\ngo 1.21\n")
w("ledgerkit/money.go", '''
    package ledgerkit

    import (
    	"errors"
    	"fmt"
    	"strconv"
    	"strings"
    )

    // Money is an amount in the smallest unit of a currency (cents for USD).
    type Money struct {
    	Amount   int64
    	Currency string
    }

    // ErrCurrencyMismatch is returned when two amounts in different currencies are combined.
    var ErrCurrencyMismatch = errors.New("ledgerkit: currency mismatch")

    // Add returns m plus other. The currencies must match.
    func (m Money) Add(other Money) (Money, error) {
    	if m.Currency != other.Currency {
    		return Money{}, ErrCurrencyMismatch
    	}
    	return Money{Amount: m.Amount + other.Amount, Currency: m.Currency}, nil
    }

    // ApplyFee returns m increased by a fee of bps basis points, rounded half to even.
    func ApplyFee(m Money, bps int) Money {
    	fee := RoundHalfEven(m.Amount*int64(bps), 10000)
    	return Money{Amount: m.Amount + fee, Currency: m.Currency}
    }

    // RoundHalfEven divides n by d and rounds a half to the nearest even integer.
    func RoundHalfEven(n, d int64) int64 {
    	q, r := n/d, n%d
    	if r < 0 {
    		r, q = -r, q-1
    	}
    	switch {
    	case 2*r > d:
    		return q + 1
    	case 2*r == d && q%2 != 0:
    		return q + 1
    	}
    	return q
    }

    // SplitEven divides m into n parts that differ by at most one unit and add up to m.
    func SplitEven(m Money, n int) []Money {
    	if n <= 0 {
    		return nil
    	}
    	base, extra := m.Amount/int64(n), m.Amount%int64(n)
    	out := make([]Money, n)
    	for i := range out {
    		out[i] = Money{Amount: base, Currency: m.Currency}
    		if int64(i) < extra {
    			out[i].Amount++
    		}
    	}
    	return out
    }

    // ParseMoney reads text such as "12.50 USD" into a Money value.
    func ParseMoney(s string) (Money, error) {
    	fields := strings.Fields(s)
    	if len(fields) != 2 {
    		return Money{}, fmt.Errorf("ledgerkit: cannot parse %q", s)
    	}
    	f, err := strconv.ParseFloat(fields[0], 64)
    	if err != nil {
    		return Money{}, err
    	}
    	return Money{Amount: int64(f*100 + 0.5), Currency: fields[1]}, nil
    }

    // FormatMoney renders m as text such as "12.50 USD".
    func FormatMoney(m Money) string {
    	return fmt.Sprintf("%d.%02d %s", m.Amount/100, m.Amount%100, m.Currency)
    }

    // ConvertCurrency converts m to another currency with a rate given in millionths of a unit.
    func ConvertCurrency(m Money, to string, rateMicros int64) Money {
    	return Money{Amount: RoundHalfEven(m.Amount*rateMicros, 1_000_000), Currency: to}
    }
''')
w("ledgerkit/ledger.go", '''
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
''')

def gomod(name):
    return f"module {M}{name}\n\ngo 1.21\n\nrequire {M}ledgerkit v0.0.0\n\nreplace {M}ledgerkit => ../ledgerkit\n"

# ---------------- billing-svc
w("billing-svc/go.mod", gomod("billing-svc"))
w("billing-svc/invoice/request.go", '''
    package invoice

    import "example.com/acme/ledgerkit"

    // Line is one billable line on an invoice.
    type Line struct {
    	SKU      string
    	Quantity int
    	Unit     ledgerkit.Money
    }

    // InvoiceRequest is what the API accepts to create an invoice.
    type InvoiceRequest struct {
    	CustomerID    string
    	Lines         []Line
    	Currency      string
    	DueDays       int
    	PurchaseOrder string
    }
''')
w("billing-svc/invoice/fees.go", '''
    package invoice

    import "example.com/acme/ledgerkit"

    const cardFeeBps = 290

    // WithCardFee adds the card processing fee to a total.
    func WithCardFee(total ledgerkit.Money) ledgerkit.Money {
    	return ledgerkit.ApplyFee(total, cardFeeBps)
    }
''')
w("billing-svc/invoice/total.go", '''
    package invoice

    import "example.com/acme/ledgerkit"

    // Total sums the lines of a request in its currency.
    func Total(req InvoiceRequest) (ledgerkit.Money, error) {
    	sum := ledgerkit.Money{Currency: req.Currency}
    	for _, l := range req.Lines {
    		line := ledgerkit.Money{Amount: l.Unit.Amount * int64(l.Quantity), Currency: l.Unit.Currency}
    		var err error
    		if sum, err = sum.Add(line); err != nil {
    			return ledgerkit.Money{}, err
    		}
    	}
    	return sum, nil
    }
''')
w("billing-svc/invoice/split.go", '''
    package invoice

    import "example.com/acme/ledgerkit"

    // Instalments splits a total into equal monthly payments.
    func Instalments(total ledgerkit.Money, months int) []ledgerkit.Money {
    	return ledgerkit.SplitEven(total, months)
    }
''')
w("billing-svc/invoice/post.go", '''
    package invoice

    import (
    	"time"

    	"example.com/acme/ledgerkit"
    )

    // Record posts the invoice total to the customer's account.
    func Record(l *ledgerkit.Ledger, req InvoiceRequest, total ledgerkit.Money) error {
    	return l.Post(ledgerkit.Entry{
    		ID:        "inv-" + req.CustomerID,
    		AccountID: req.CustomerID,
    		Delta:     total,
    		At:        time.Now(),
    		Memo:      "invoice " + req.PurchaseOrder,
    	})
    }
''')
w("billing-svc/invoice/format.go", '''
    package invoice

    import "example.com/acme/ledgerkit"

    // Describe renders a total for the invoice footer.
    func Describe(total ledgerkit.Money) string {
    	return "Total due: " + ledgerkit.FormatMoney(total)
    }
''')

# ---------------- reports-svc
w("reports-svc/go.mod", gomod("reports-svc"))
w("reports-svc/importer/csv.go", '''
    package importer

    import (
    	"encoding/csv"
    	"io"

    	"example.com/acme/ledgerkit"
    )

    // Amounts reads the first column of a CSV file as money values.
    func Amounts(r io.Reader) ([]ledgerkit.Money, error) {
    	rows, err := csv.NewReader(r).ReadAll()
    	if err != nil {
    		return nil, err
    	}
    	var out []ledgerkit.Money
    	for _, row := range rows {
    		m, err := ledgerkit.ParseMoney(row[0])
    		if err != nil {
    			return nil, err
    		}
    		out = append(out, m)
    	}
    	return out, nil
    }
''')
w("reports-svc/rollup/daily.go", '''
    package rollup

    import "example.com/acme/ledgerkit"

    // Daily averages a day's amounts, rounding half to even.
    func Daily(amounts []ledgerkit.Money) ledgerkit.Money {
    	if len(amounts) == 0 {
    		return ledgerkit.Money{}
    	}
    	var total int64
    	for _, a := range amounts {
    		total += a.Amount
    	}
    	return ledgerkit.Money{Amount: ledgerkit.RoundHalfEven(total, int64(len(amounts))), Currency: amounts[0].Currency}
    }
''')
w("reports-svc/rollup/fees.go", '''
    package rollup

    // ApplyFee adds a flat reporting surcharge in whole units. It is unrelated to any shared library:
    // the reports service computes its own surcharge so that reports stay stable when pricing changes.
    func ApplyFee(amount int64, surcharge int64) int64 {
    	return amount + surcharge
    }
''')
w("reports-svc/rollup/notes.go", '''
    package rollup

    // Notes for maintainers.
    //
    // Pricing used to call ledgerkit.ApplyFee here, but that was removed in favour of the flat
    // surcharge in fees.go. Do not reintroduce the dependency.
    const notes = "see fees.go"
''')
w("reports-svc/export/convert.go", '''
    package export

    import "example.com/acme/ledgerkit"

    // InEuros converts an amount at a fixed monthly rate.
    func InEuros(m ledgerkit.Money) ledgerkit.Money {
    	return ledgerkit.ConvertCurrency(m, "EUR", 920_000)
    }
''')

# ---------------- notify-svc
w("notify-svc/go.mod", gomod("notify-svc"))
w("notify-svc/webhook/entry.go", '''
    package webhook

    import (
    	"time"

    	"example.com/acme/ledgerkit"
    )

    // Payload is the JSON body sent to subscribers.
    type Payload struct {
    	Entry ledgerkit.Entry
    	Sent  time.Time
    }

    // ForEntry wraps a ledger entry for delivery.
    func ForEntry(e ledgerkit.Entry) Payload {
    	return Payload{Entry: e, Sent: time.Now()}
    }
''')
w("notify-svc/webhook/format.go", '''
    package webhook

    import "example.com/acme/ledgerkit"

    // Summary is the one-line text sent in alerts.
    func Summary(m ledgerkit.Money) string {
    	return "amount " + ledgerkit.FormatMoney(m)
    }
''')
w("notify-svc/alerts/reconcile.go", '''
    package alerts

    import "example.com/acme/ledgerkit"

    // Drift returns the entry IDs that differ between our books and a partner's.
    func Drift(ours, theirs []ledgerkit.Entry) []string {
    	var ids []string
    	for _, m := range ledgerkit.Reconcile(ours, theirs) {
    		ids = append(ids, m.EntryID)
    	}
    	return ids
    }
''')
print("wrote", sorted(os.listdir(OUT)))
