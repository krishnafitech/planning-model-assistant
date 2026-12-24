# Data Loads and Allocations

## Data Loads

### General Ledger Load

Actual costs and revenue are loaded from the general ledger every night at 02:30. Only posted journals are picked up, so drafts do not appear in the model. The last nightly load for a month runs on working day 6, and after that the month is closed.

### Patient Statistics Load

Patient days, admissions and visits come from the hospital information system. This file arrives once a week, on Monday morning, and covers the week up to Sunday. Figures for the latest week are provisional until the coding team has reviewed them.

### Load Errors

If a load contains an unknown department or account, the whole file is rejected and the old data stays in place. An email goes to the data team mailbox with a list of the rejected rows. After the mapping table has been corrected, the load can be restarted by hand from the admin page.

## Shared Service Allocations

The costs of entity 900 are charged to the hospitals once a month, after the ledger is closed. IT is shared out by number of devices, cleaning by floor area, and HR and payroll by headcount. The keys are refreshed each October and stay the same for the full year. Hospitals cannot overwrite the charge they receive.
