![Published 2026-11-20](tools/badges/published-2026-11-20.svg)

# Employers

## Goal

List some employers in Singapore, the Bay Area and New York City, and their recent employment opportunities.

## Motivations

- Look for employment opportunities more quickly by area, ecosystem, supply chain, role category, degree, people language and programming language,
- Keep track chronologically of newly created, recently modified or newly discovered employment opportunities.

## Deliverables

1. [`employers/`](employers/): the 345 employers, A to Z.
2. [`employment_opportunities/`](employment_opportunities/): one folder per area, then one folder per date (`{YYYY-MM-DD}/`, Singapore time), then one folder per filter (`by_ecosystem/`, `by_supply_chain/`, `by_role_category/`, `by_degree/`, `by_people_language/`, `by_programming_language/`) and one folder per option. Each option's README lists the employment opportunities, by Employer A to Z and then Role Title A to Z; each role title links to the role's webpage. A date folder holds the listings dated up to 23:59 (Singapore time) that day and at most 7 days old then. On 2026-11-19: Singapore (195), Bay Area (1155), New York City (262) employment opportunities.
3. [`appendix/`](appendix/): one folder per filter menu, listing the options the Some Employers in Singapore web app shows. It does not include which employers or listings match each option.

The files are written by [`tools/build_employers_repo.py`](tools/build_employers_repo.py) from the web app's data.

## Disclaimers

1. This repository and/or its author is not affiliated with, endorsed by, or sponsored by any of the employers listed. The job listing information in this repository is collected via automated retrieval from a respective employer's publicly available careers webpages, and the information remains the property of the employer. In addition, the job listing information in this repository is used for a personal, non-commercial project that aggregates and presents this information for the author's convenience.
2. The data is presented on a best-effort basis, and there is no guarantee for accuracy, comprehensiveness and/or freshness.

## Licence

No licence is granted. All rights reserved.
