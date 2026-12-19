# Integrations

## General Ledger Load

Actuals are loaded from the general ledger every night at 02:00 Eastern during the close and once a week otherwise. The load replaces the whole open month and does not append. If the load total differs from the ledger by more than 100 dollars, the job fails and emails the Integration Lead. Closed months can be reloaded only with approval from the Corporate Controller.

## Payroll Feed

The payroll feed arrives as a flat file after each biweekly pay run. It updates actual wages and headcount by position. Employee names are removed before the file reaches the model and only an employee number is kept. Rejected records are written to an error log that the HR Systems Analyst clears within two business days.

# Security

## User Roles

There are four roles: Viewer, Planner, Approver and Administrator. Planners can edit only the cost centers they are assigned to. Access is requested through the service desk and needs approval from the employee's manager. Accounts with no sign-in for 90 days are disabled.

## Salary Visibility

Individual salaries are visible only to HR Business Partners and the FP&A Director. Everyone else sees personnel cost as a total by cost center. A cost center with fewer than three employees shows its total at terminal level instead. Every export of salary data is logged.
