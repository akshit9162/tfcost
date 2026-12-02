# v1r: 15/29 within 5% of Infracost

| case | status | reference $ | agent $ | error % | pass | seconds | tokens |
|---|---|---|---|---|---|---|---|
| infracost-example | ok | 294.18 | 294.18 | 0.0 | yes | 46.3 | 11052 |
| ec2-complete | ok | 449.37 | 555.25 | 23.6 | no | 70.8 | 241324 |
| rds-postgres | ok | 311.55 | 310.55 | -0.3 | yes | 50.5 | 90492 |
| rds-mysql | ok | 660.45 | 333.41 | -49.5 | no | 48.3 | 63872 |
| rds-mssql | no_estimate | 220.81 | None | None | no | 202.9 | 450626 |
| rds-replica-postgres | ok | 209.81 | 308.03 | 46.8 | no | 38.1 | 46009 |
| vpc-complete | ok | 179.58 | 35.04 | -80.5 | no | 127.3 | 447242 |
| alb-complete | ok | 28.48 | 28.48 | 0.0 | yes | 137.3 | 353175 |
| nlb-complete | ok | 23.44 | 23.44 | 0.0 | yes | 112.9 | 152999 |
| eks-managed-ng | ok | 495.48 | 493.48 | -0.4 | yes | 115.9 | 170727 |
| eks-self-managed-ng | ok | 183.04 | 497.0 | 171.5 | no | 170.6 | 417442 |
| redis-cluster | ok | 24.82 | 24.82 | 0.0 | yes | 15.9 | 24750 |
| memcached-cluster | ok | 49.64 | 49.64 | 0.0 | yes | 20.2 | 24809 |
| redis-replication | ok | 24.82 | 24.82 | 0.0 | yes | 21.8 | 50839 |
| asg-complete | ok | 1684.86 | 1831.96 | 8.7 | no | 110.0 | 415865 |
| dynamodb-autoscaling | ok | 3.22 | 0.0 | -100.0 | no | 52.4 | 53141 |
| aurora-postgres | ok | 2596.15 | 2595.15 | -0.0 | yes | 41.7 | 57196 |
| learn-eks | ok | 158.7 | 153.8 | -3.1 | yes | 1247.0 | 276324 |
| learn-variables | ok | 102.49 | 102.49 | 0.0 | yes | 940.0 | 117672 |
| learn-count | ok | 102.49 | 69.64 | -32.1 | no | 1088.7 | 227184 |
| learn-for-each | ok | 102.49 | 69.64 | -32.1 | no | 1062.4 | 273761 |
| learn-rds | ok | 13.71 | 13.71 | 0.0 | yes | 152.6 | 96969 |
| learn-asg | ok | 27.79 | 25.69 | -7.6 | no | 35.4 | 98502 |
| learn-modules | ok | 82.48 | 49.63 | -39.8 | no | 48.7 | 132545 |
| cloudposse-ec2 | ok | 10.79 | 8.59 | -20.4 | no | 127.7 | 212700 |
| rds-enhanced-monitoring | ok | 370.79 | 207.27 | -44.1 | no | 62.3 | 76286 |
| valkey-replication | ok | 19.86 | 19.86 | 0.0 | yes | 28.3 | 56527 |
| aurora-mysql | ok | 1578.53 | 1553.44 | -1.6 | yes | 35.1 | 101269 |
| aurora-autoscaling | ok | 221.92 | 221.92 | 0.0 | yes | 20.1 | 35288 |
