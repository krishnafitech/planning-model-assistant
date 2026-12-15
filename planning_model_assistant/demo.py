"""Write a small synthetic model documentation folder."""
import os

DOCS = {
    "01_overview.md": """# Model overview

The model plans revenue, workforce and operating expenses for a fictional software company.
The fiscal year starts in February. The plan runs monthly for three years.

## Levels

The level structure has three regions: Americas, EMEA and APAC.
Each region rolls up cost centers. Shared Services is an elimination level and holds intercompany charges.

## Dimensions

Dimensions are Product, Customer Segment and Spend Category.
Spend Category is only used on the Operating Expenses sheet.
""",
    "02_sheets.md": """# Sheets

## Personnel

The Personnel sheet is a modeled sheet with one row per worker or to-be-hired role.
Salary, bonus and benefits are calculated from the Base Salary, Bonus Target and Benefits Rate columns.
Benefits Rate is a global assumption of 22 percent of salary.
Workers load from the HR system every Monday.

## Operating Expenses

The Operating Expenses sheet is a standard sheet entered by budget owners at cost center level.
Travel and Software are entered by Spend Category.

## Revenue

The Revenue sheet is a cube sheet by Product and Customer Segment.
Bookings drive revenue through a 12 month recognition schedule.
""",
    "03_versions.md": """# Versions

## Actuals

Actuals are locked through the last closed month. They load from the general ledger on business day 3.

## FY27 Budget

FY27 Budget is the working budget version. It was copied from the 9+3 Forecast and is open for input until approval.

## 9+3 Forecast

The 9+3 Forecast holds nine months of actuals and three months of forecast. It is locked.
""",
    "04_integration.md": """# Integration

## GL actuals

GL actuals load through a scheduled import from the ERP trial balance.
Source accounts map to plan accounts through the account mapping table.
Unmapped accounts go to the Suspense account and are reviewed by the FP&A team each close.

## HR workers

Worker data loads from the HR system every Monday at 6 AM.
Terminated workers are end-dated, not deleted.
""",
}

FORMULAS = """Account,Formula
Revenue_Total,ACCT.Subscription_Revenue + ACCT.Services_Revenue
Subscription_Revenue,ACCT.Bookings * ACCT.Recognition_Rate
Gross_Margin,ACCT.Revenue_Total - ACCT.Cost_of_Revenue
Benefits,ACCT.Base_Salary * ACCT.Benefits_Rate
Total_Personnel_Cost,ACCT.Base_Salary + ACCT.Bonus + ACCT.Benefits
Operating_Income,ACCT.Gross_Margin - ACCT.Total_Personnel_Cost - ACCT.Operating_Expenses
"""


def write_demo_docs(folder):
    os.makedirs(folder, exist_ok=True)
    for name, text in DOCS.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text)
    with open(os.path.join(folder, "formulas.csv"), "w", encoding="utf-8") as f:
        f.write(FORMULAS)
    return folder
