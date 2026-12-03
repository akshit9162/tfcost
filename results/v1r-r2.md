# v1r-r2: 17/29 within 5% of Infracost

| case | status | reference $ | agent $ | error % | pass | seconds | tokens |
|---|---|---|---|---|---|---|---|
| infracost-example | ok | 294.18 | 294.18 | 0.0 | yes | 23.0 | 8814 |
| ec2-complete | ok | 449.37 | 8256.89 | 1737.4 | no | 95.9 | 411581 |
| rds-postgres | ok | 311.55 | 310.55 | -0.3 | yes | 48.3 | 84748 |
| rds-mysql | ok | 660.45 | 333.41 | -49.5 | no | 83.5 | 74145 |
| rds-mssql | ok | 220.81 | 128.83 | -41.7 | no | 160.5 | 431578 |
| rds-replica-postgres | ok | 209.81 | 310.55 | 48.0 | no | 43.4 | 55507 |
| vpc-complete | ok | 179.58 | 35.04 | -80.5 | no | 70.3 | 339039 |
| alb-complete | ok | 28.48 | 28.48 | 0.0 | yes | 64.9 | 183293 |
| nlb-complete | ok | 23.44 | 23.44 | 0.0 | yes | 106.7 | 131844 |
| eks-managed-ng | ok | 495.48 | 502.28 | 1.4 | yes | 91.6 | 393917 |
| eks-self-managed-ng | ok | 183.04 | 497.0 | 171.5 | no | 111.9 | 290763 |
| redis-cluster | ok | 24.82 | 24.82 | 0.0 | yes | 38.3 | 37222 |
| memcached-cluster | ok | 49.64 | 49.64 | 0.0 | yes | 52.2 | 28790 |
| redis-replication | ok | 24.82 | 24.82 | 0.0 | yes | 72.7 | 69451 |
| asg-complete | ok | 1684.86 | 1720.5 | 2.1 | yes | 89.3 | 375337 |
| dynamodb-autoscaling | ok | 3.22 | 0.0 | -100.0 | no | 80.6 | 64640 |
| aurora-postgres | ok | 2596.15 | 2595.15 | -0.0 | yes | 32.0 | 41230 |
| learn-eks | ok | 158.7 | 151.4 | -4.6 | yes | 56.5 | 67933 |
| learn-variables | ok | 102.49 | 102.49 | 0.0 | yes | 158.8 | 161805 |
| learn-count | ok | 102.49 | 69.64 | -32.1 | no | 100.8 | 145639 |
| learn-for-each | ok | 102.49 | 69.64 | -32.1 | no | 68.9 | 341930 |
| learn-rds | ok | 13.71 | 13.71 | 0.0 | yes | 37.3 | 61818 |
| learn-asg | ok | 27.79 | 25.69 | -7.6 | no | 74.7 | 23496 |
| learn-modules | ok | 82.48 | 82.48 | 0.0 | yes | 41.5 | 196630 |
| cloudposse-ec2 | ok | 10.79 | 8.59 | -20.4 | no | 203.3 | 233459 |
| rds-enhanced-monitoring | ok | 370.79 | 207.27 | -44.1 | no | 29.2 | 65463 |
| valkey-replication | ok | 19.86 | 19.86 | 0.0 | yes | 31.0 | 44813 |
| aurora-mysql | ok | 1578.53 | 1553.44 | -1.6 | yes | 28.4 | 38355 |
| aurora-autoscaling | ok | 221.92 | 221.92 | 0.0 | yes | 35.1 | 102066 |
