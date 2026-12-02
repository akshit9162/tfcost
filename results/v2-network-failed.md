# v2: 1/29 within 5% of Infracost

| case | status | reference $ | agent $ | error % | pass | seconds | tokens |
|---|---|---|---|---|---|---|---|
| infracost-example | ok | 294.18 | 294.18 | 0.0 | yes | 61.9 | 11486 |
| ec2-complete | ok | 449.37 | 571.9 | 27.3 | no | 168.2 | 254680 |
| rds-postgres | ok | 311.55 | 512.76 | 64.6 | no | 288.7 | 231495 |
| rds-mysql | error | 660.45 | None | None | no | 257.6 | 91904 |
| rds-mssql | error | 220.81 | None | None | no | 257.7 | 48072 |
| rds-replica-postgres | ok | 209.81 | 310.55 | 48.0 | no | 15.3 | 43244 |
| vpc-complete | ok | 179.58 | 35.04 | -80.5 | no | 99.3 | 170322 |
| alb-complete | error | 28.48 | None | None | no | 177.0 | 1522 |
| nlb-complete | error | 23.44 | None | None | no | 153.9 | 48967 |
| eks-managed-ng | error | 495.48 | None | None | no | 144.0 | 5433 |
| eks-self-managed-ng | error | 183.04 | None | None | no | 136.7 | 0 |
| redis-cluster | error | 24.82 | None | None | no | 136.4 | 0 |
| memcached-cluster | error | 49.64 | None | None | no | 137.5 | 0 |
| redis-replication | error | 24.82 | None | None | no | 137.4 | 0 |
| asg-complete | error | 1684.86 | None | None | no | 136.0 | 0 |
| dynamodb-autoscaling | error | 3.22 | None | None | no | 137.3 | 0 |
| aurora-postgres | error | 2596.15 | None | None | no | 136.4 | 0 |
| learn-eks | error | 158.7 | None | None | no | 136.2 | 0 |
| learn-variables | error | 102.49 | None | None | no | 137.1 | 0 |
| learn-count | error | 102.49 | None | None | no | 136.3 | 0 |
| learn-for-each | error | 102.49 | None | None | no | 136.3 | 0 |
| learn-rds | error | 13.71 | None | None | no | 136.4 | 0 |
| learn-asg | error | 27.79 | None | None | no | 136.6 | 0 |
| learn-modules | error | 82.48 | None | None | no | 136.5 | 0 |
| cloudposse-ec2 | error | 10.79 | None | None | no | 136.4 | 0 |
| rds-enhanced-monitoring | error | 370.79 | None | None | no | 136.5 | 0 |
| valkey-replication | error | 19.86 | None | None | no | 136.4 | 0 |
| aurora-mysql | error | 1578.53 | None | None | no | 136.5 | 0 |
| aurora-autoscaling | error | 221.92 | None | None | no | 136.2 | 0 |
