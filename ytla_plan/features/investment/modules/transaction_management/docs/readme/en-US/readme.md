# investment - transaction_management

Transaction record management module. Owns `transaction.db` under the current module.

## Endpoints (all POST)

- `/transaction_management/funds`: fund list ordered by latest transaction date descending
- `/transaction_management/transactions`: fund transaction history ordered by date and transaction id descending
- `/transaction_management/pending`: all x1 / x8 transactions
- `/transaction_management/transaction`: single transaction
- `/transaction_management/add`: add transaction (x1 only: 01/11/21/31/41)
- `/transaction_management/update`: edit/confirm (category immutable; x1 -> x1/x8/x9, x8 -> x9, x9 read-only)
- `/transaction_management/delete`: physical delete (any status)
