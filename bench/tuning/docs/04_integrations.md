# Integrations

## General ledger load

Actuals are imported from the general ledger on working day 4. Amounts are loaded by account, cost center and month. The load stops if the trial balance does not tie.

## Worker load

Workers are imported from the HR system every Sunday night. Terminated workers get an end date and stay on the sheet until year end.

## CRM load

Open opportunities are imported from the CRM system every morning at 7. Only opportunities with a probability of 60 percent or more are used.

## Account mapping

Each ledger account maps to one plan account. Unmapped ledger accounts are posted to account 9999 and reviewed by the finance systems analyst.

## Exchange rates

Budget exchange rates are fixed in December and stay the same for the whole year. Forecast rates are updated on the last day of each month from the treasury file.
