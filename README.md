# tfcost

An agent that prices the AWS infrastructure a Terraform repository deploys.

## Outcome

Given a public GitHub repository (pinned to a commit) that contains Terraform, return the
monthly on-demand AWS cost of what it deploys, line by line with the price-list SKU and unit
price for each line and every assumption it made, with a total within 5% of Infracost's
estimate for the same commit.
