# v1: 11/29 within 5% of Infracost

| case | status | reference $ | agent $ | error % | pass | seconds | tokens |
|---|---|---|---|---|---|---|---|
| infracost-example | ok | 294.18 | 294.18 | 0.0 | yes | 79.7 | 13854 |
| ec2-complete | ok | 449.37 | 743.63 | 65.5 | no | 659.1 | 653372 |
| rds-postgres | ok | 311.55 | 308.03 | -1.1 | yes | 289.6 | 205053 |
| rds-mysql | ok | 660.45 | 333.41 | -49.5 | no | 313.2 | 171360 |
| rds-mssql | ok | 220.81 | 128.83 | -41.7 | no | 793.0 | 302548 |
| rds-replica-postgres | ok | 209.81 | 310.55 | 48.0 | no | 245.2 | 137122 |
| vpc-complete | ok | 179.58 | 35.04 | -80.5 | no | 276.2 | 136416 |
| alb-complete | ok | 28.48 | 28.48 | 0.0 | yes | 275.3 | 257950 |
| nlb-complete | ok | 23.44 | 23.44 | 0.0 | yes | 534.1 | 615677 |
| eks-managed-ng | ok | 495.48 | 497.0 | 0.3 | yes | 310.2 | 390558 |
| eks-self-managed-ng | ok | 183.04 | 497.0 | 171.5 | no | 444.3 | 323407 |
| redis-cluster | ok | 24.82 | 24.82 | 0.0 | yes | 179.2 | 50881 |
| memcached-cluster | ok | 49.64 | 49.64 | 0.0 | yes | 197.8 | 85156 |
| redis-replication | ok | 24.82 | 24.82 | 0.0 | yes | 143.2 | 36728 |
| asg-complete | ok | 1684.86 | 1768.93 | 5.0 | yes | 417.1 | 621456 |
| dynamodb-autoscaling | ok | 3.22 | 0.0 | -100.0 | no | 175.0 | 53578 |
| aurora-postgres | ok | 2596.15 | 2595.15 | -0.0 | yes | 204.7 | 83595 |
| learn-eks | ok | 158.7 | 120.95 | -23.8 | no | 614.4 | 488245 |
| learn-variables | no_estimate | 102.49 | None | None | no | 595.9 | 951832 |
| learn-count | no_estimate | 102.49 | None | None | no | 784.5 | 657562 |
| learn-for-each | ok | 102.49 | 69.64 | -32.1 | no | 366.2 | 182226 |
| learn-rds | ok | 13.71 | 13.71 | 0.0 | yes | 228.3 | 126373 |
| learn-asg | error | 27.79 | None | None | no | 409.3 | 86888 |
| learn-modules | error | 82.48 | None | None | no | 301.7 | 15883 |
| cloudposse-ec2 | error | 10.79 | None | None | no | 271.3 | 10400 |
| rds-enhanced-monitoring | error | 370.79 | None | None | no | 160.4 | 0 |
| valkey-replication | error | 19.86 | None | None | no | 166.8 | 0 |
| aurora-mysql | error | 1578.53 | None | None | no | 169.2 | 0 |
| aurora-autoscaling | error | 221.92 | None | None | no | 146.6 | 0 |
