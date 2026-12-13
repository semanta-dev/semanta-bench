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
