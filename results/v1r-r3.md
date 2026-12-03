# v1r-r3: 12/29 within 5% of Infracost

| case | status | reference $ | agent $ | error % | pass | seconds | tokens |
|---|---|---|---|---|---|---|---|
| infracost-example | ok | 294.18 | 294.18 | 0.0 | yes | 22.7 | 8484 |
| ec2-complete | ok | 449.37 | 18577.65 | 4034.2 | no | 86.8 | 313860 |
| rds-postgres | no_estimate | 311.55 | None | None | no | 868.2 | 642417 |
| rds-mysql | ok | 660.45 | 333.41 | -49.5 | no | 103.0 | 49569 |
| rds-mssql | ok | 220.81 | 128.83 | -41.7 | no | 119.6 | 221139 |
| rds-replica-postgres | ok | 209.81 | 310.55 | 48.0 | no | 32.9 | 60141 |
| vpc-complete | ok | 179.58 | 35.04 | -80.5 | no | 73.6 | 536588 |
| alb-complete | ok | 28.48 | 28.48 | 0.0 | yes | 133.9 | 240237 |
| nlb-complete | ok | 23.44 | 23.44 | 0.0 | yes | 78.0 | 433559 |
| eks-managed-ng | ok | 495.48 | 511.08 | 3.1 | yes | 107.6 | 644836 |
| eks-self-managed-ng | ok | 183.04 | 497.0 | 171.5 | no | 84.5 | 301631 |
| redis-cluster | ok | 24.82 | 24.82 | 0.0 | yes | 36.0 | 33786 |
| memcached-cluster | ok | 49.64 | 49.64 | 0.0 | yes | 18.1 | 23578 |
| redis-replication | ok | 24.82 | 24.82 | 0.0 | yes | 49.5 | 24839 |
| asg-complete | ok | 1684.86 | 1723.8 | 2.3 | yes | 58.6 | 271656 |
| dynamodb-autoscaling | ok | 3.22 | 0.0 | -100.0 | no | 39.1 | 65090 |
| aurora-postgres | ok | 2596.15 | 1997.28 | -23.1 | no | 45.6 | 109511 |
| learn-eks | ok | 158.7 | 153.8 | -3.1 | yes | 80.9 | 396708 |
| learn-variables | ok | 102.49 | 119.42 | 16.5 | no | 249.6 | 405262 |
| learn-count | ok | 102.49 | 36.79 | -64.1 | no | 48.9 | 146002 |
| learn-for-each | ok | 102.49 | 69.64 | -32.1 | no | 41.1 | 106120 |
| learn-rds | ok | 13.71 | 13.71 | 0.0 | yes | 26.8 | 60619 |
| learn-asg | ok | 27.79 | 25.69 | -7.6 | no | 114.6 | 124375 |
| learn-modules | ok | 82.48 | 64.82 | -21.4 | no | 175.6 | 208103 |
| cloudposse-ec2 | ok | 10.79 | 8.59 | -20.4 | no | 40.1 | 111714 |
| rds-enhanced-monitoring | ok | 370.79 | 212.33 | -42.7 | no | 48.4 | 65951 |
| valkey-replication | ok | 19.86 | 19.86 | 0.0 | yes | 21.1 | 31906 |
| aurora-mysql | ok | 1578.53 | 1553.44 | -1.6 | yes | 103.0 | 462625 |
| aurora-autoscaling | ok | 221.92 | 195.64 | -11.8 | no | 66.7 | 148859 |
