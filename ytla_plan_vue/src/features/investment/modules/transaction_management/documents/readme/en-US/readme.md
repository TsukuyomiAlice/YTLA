# investment - transaction_management

Fund transaction record management module. Owns reads and writes of `transaction.db`.

- Default main area: fund code search plus funds that appeared in the transaction DB (latest transaction date descending).
- Default sub area: transactions not yet confirmed or completed (x1 / x8).
- With a fund selected: main area shows that fund's history (date descending, transaction id descending; any status can be deleted); sub area defaults to the add form.
- With a transaction selected: sub area shows detail/edit/confirm form (x1 -> x1/x8/x9, x8 -> x9, x9 read-only; any status can be deleted).
