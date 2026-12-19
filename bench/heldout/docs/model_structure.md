# Model Structure

## Hospitals and Entities

The group has five hospitals and one shared service entity, each with its own three-digit entity code. Entity 100 is Lindenfield Central, the largest site with 420 beds. Entity 900 holds the shared services and has no patients. Transactions between entities are eliminated in entity 999.

## Departments

Every department has a four-digit number, and the first digit shows its type. Numbers starting with 1 are wards, 2 are theatres, 3 are outpatient clinics, 4 are diagnostics and 7 are administration. A new department is requested from the model owner at least ten working days before it is needed. Departments are never deleted, only marked inactive.

## Account Conventions

Account names use underscores instead of spaces. Revenue and cost are both entered as positive numbers, and the model subtracts cost when it calculates the margin. Accounts ending in _Rate or _Share are assumptions and do not add up across months.

## Currency and Inflation

### Exchange Rates

The reporting currency is the euro. The Altmoor hospital plans in Swiss francs, and its figures are translated at the average monthly rate. The treasury team sets the budget rate once in May, and it stays fixed for the whole budget year.

### Inflation Rates

General price inflation is set at 2.4 percent per year and drug price inflation at 5.1 percent. Both rates take effect in January rather than at the start of the fiscal year. Inflation is not applied to wages, rent or depreciation.
