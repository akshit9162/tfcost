# Run v1r-r3-eks-self-managed-ng

## Input
```
{
  "repo": "terraform-aws-modules/terraform-aws-eks",
  "ref": "25c846a384bc66d16cc801d2f851431deb38de5d",
  "path": "examples/self-managed-node-group",
  "model": "google/gemini-3.5-flash-lite"
}
```

### 2. retrieval  (+0.0s)
```
{
  "what": "repo snapshot",
  "repo": "terraform-aws-modules/terraform-aws-eks",
  "ref": "25c846a384bc66d16cc801d2f851431deb38de5d",
  "downloaded": false,
  "ms": 0
}
```

### 3. model_call  (+4.216s)
tokens in 1140, out 155, thinking 0 · 4215 ms
```
Plan:
1. List Terraform files in `repo/examples/self-managed-node-group` and read them to understand the architecture, variables, and module sources.
2. Fetch and inspect any local or remote modules called (e.g. `terraform-aws-modules/eks/aws`).
3. Determine the AWS region.
4. Identify all billable resources, evaluate counts/for_each, and query their SKUs.
5. Submit the cost estimate using `submit_estimate`.

Let's start by listing files in `repo/examples/self-managed-node-group`.
```

### 4. tool_call  (+4.221s)
`list_files` · 3 ms
**input**
```
{
  "path": "repo/examples/self-managed-node-group"
}
```
**output**
```
{
  "path": "repo/examples/self-managed-node-group",
  "files": [
    "eks-al2023.tf",
    "eks-bottlerocket.tf",
    "main.tf",
    "outputs.tf",
    "variables.tf",
    "versions.tf"
  ],
  "total": 6
}
```

### 5. model_call  (+7.622s)
tokens in 1338, out 30, thinking 0 · 3399 ms

### 6. tool_call  (+7.625s)
`read_file` · 2 ms
**input**
```
{
  "path": "repo/examples/self-managed-node-group/main.tf"
}
```
**output**
```
{
  "path": "repo/examples/self-managed-node-group/main.tf",
  "content": "provider \"aws\" {\n  region = local.region\n}\n\ndata \"aws_availability_zones\" \"available\" {\n  # Exclude local zones\n  filter {\n    name   = \"opt-in-status\"\n    values = [\"opt-in-not-required\"]\n  }\n}\n\nlocals {\n  name   = \"ex-self-mng\"\n  region = \"eu-west-1\"\n\n  vpc_cidr = \"10.0.0.0/16\"\n  azs      = slice(data.aws_availability_zones.available.names, 0, 3)\n\n  tags = {\n    Example    = local.name\n    GithubRepo = \"terraform-aws-eks\"\n    GithubOrg  = \"terraform-aws-modules\"\n  }\n}\n\n################################################################################\n# VPC\n################################################################################\n\nmodule \"vpc\" {\n  source  = \"terraform-aws-modules/vpc/aws\"\n  version = \"~> 6.0\"\n\n  name = local.name\n  cidr = local.vpc_cidr\n\n  azs             = local.azs\n  private_subnets = [for k, v in local.azs : cidrsubnet(local.vpc_cidr, 4, k)]\n  public_subnets  = [for k, v in local.azs : cidrsubnet(local.vpc_cidr, 8, k + 48)]\n  intra_subnets   = [for k, v in local.azs : cidrsubnet(local.vpc_cidr, 8, k + 52)]\n\n  enable_nat_gateway = true\n  single_nat_gateway = true\n\n  public_subnet_tags = {\n    \"kubernetes.io/role/elb\" = 1\n  }\n\n  private_subnet_tags = {\n    \"kubernetes.io/role/internal-elb\" = 1\n  }\n\n  tags = local.tags\n}\n"
}
```

### 7. model_call  (+11.972s)
tokens in 1827, out 36, thinking 0 · 4347 ms

### 8. tool_call  (+11.979s)
`read_file` · 4 ms
**input**
```
{
  "path": "repo/examples/self-managed-node-group/eks-al2023.tf"
}
```
**output**
```
{
  "path": "repo/examples/self-managed-node-group/eks-al2023.tf",
  "content": "module \"eks_al2023\" {\n  source  = \"terraform-aws-modules/eks/aws\"\n  version = \"~> 21.0\"\n\n  name               = \"${local.name}-al2023\"\n  kubernetes_version = \"1.33\"\n\n  # EKS Addons\n  addons = {\n    coredns = {}\n    eks-pod-identity-agent = {\n      before_compute = true\n    }\n    kube-proxy = {}\n    vpc-cni = {\n      before_compute = true\n    }\n  }\n\n  vpc_id     = module.vpc.vpc_id\n  subnet_ids = module.vpc.private_subnets\n\n  self_managed_node_groups = {\n    example = {\n      ami_type      = \"AL2023_x86_64_STANDARD\"\n      instance_type = \"m6i.large\"\n\n      min_size = 2\n      max_size = 5\n      # This value is ignored after the initial creation\n      # https://github.com/bryantbiggs/eks-desired-size-hack\n      desired_size = 2\n\n      # This is not required - demonstrates how to pass additional configuration to nodeadm\n      # Ref https://awslabs.github.io/amazon-eks-ami/nodeadm/doc/api/\n      cloudinit_pre_nodeadm = [\n        {\n          content_type = \"application/node.eks.aws\"\n          content      = <<-EOT\n            ---\n            apiVersion: node.eks.aws/v1alpha1\n            kind: NodeConfig\n            spec:\n              kubelet:\n                config:\n                  shutdownGracePeriod: 30s\n          EOT\n        }\n      ]\n    }\n  }\n\n  tags = local.tags\n}\n"
}
```

### 9. model_call  (+14.558s)
tokens in 2309, out 34, thinking 0 · 2579 ms

### 10. tool_call  (+14.561s)
`read_file` · 2 ms
**input**
```
{
  "path": "repo/examples/self-managed-node-group/eks-bottlerocket.tf"
}
```
**output**
```
{
  "path": "repo/examples/self-managed-node-group/eks-bottlerocket.tf",
  "content": "module \"eks_bottlerocket\" {\n  source  = \"terraform-aws-modules/eks/aws\"\n  version = \"~> 21.0\"\n\n  name               = \"${local.name}-bottlerocket\"\n  kubernetes_version = \"1.33\"\n\n  # EKS Addons\n  addons = {\n    coredns = {}\n    eks-pod-identity-agent = {\n      before_compute = true\n    }\n    kube-proxy = {}\n    vpc-cni = {\n      before_compute = true\n    }\n  }\n\n  vpc_id     = module.vpc.vpc_id\n  subnet_ids = module.vpc.private_subnets\n\n  self_managed_node_groups = {\n    example = {\n      ami_type      = \"BOTTLEROCKET_x86_64\"\n      instance_type = \"m6i.large\"\n\n      min_size = 2\n      max_size = 5\n      # This value is ignored after the initial creation\n      # https://github.com/bryantbiggs/eks-desired-size-hack\n      desired_size = 2\n\n      # This is not required - demonstrates how to pass additional configuration\n      # Ref https://bottlerocket.dev/en/os/1.19.x/api/settings/\n      bootstrap_extra_args = <<-EOT\n        # The admin host container provides SSH access and runs with \"superpowers\".\n        # It is disabled by default, but can be disabled explicitly.\n        [settings.host-containers.admin]\n        enabled = false\n\n        # The control host container provides out-of-band access via SSM.\n        # It is enabled by default, and can be disabled if you do not expect to use SSM.\n        # This could leave you with no way to access the API and change settings on an existing node!\n        [settings.host-containers.control]\n        enabled = true\n\n        # extra args added\n        [settings.kernel]\n        lockdown = \"integrity\"\n      EOT\n    }\n  }\n\n  tags = local.tags\n}\n"
}
```

### 11. model_call  (+17.542s)
tokens in 2845, out 35, thinking 0 · 2980 ms

### 12. tool_call  (+18.268s)
`fetch_module` · 723 ms
**input**
```
{
  "version": "~> 6.0",
  "source": "terraform-aws-modules/vpc/aws"
}
```
**output**
```
{
  "source": "terraform-aws-modules/vpc/aws",
  "version": "6.9.0",
  "path": "modules/terraform-aws-modules__terraform-aws-vpc/de96717ffa9ef9315ea14687055c0d53f85db5c6",
  "downloaded": false
}
```

### 13. model_call  (+21.241s)
tokens in 2944, out 36, thinking 0 · 2972 ms

### 14. tool_call  (+23.274s)
`fetch_module` · 2032 ms
**input**
```
{
  "source": "terraform-aws-modules/eks/aws",
  "version": "~> 21.0"
}
```
**output**
```
{
  "source": "terraform-aws-modules/eks/aws",
  "version": "21.30.2",
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d",
  "downloaded": false
}
```

### 15. model_call  (+24.923s)
tokens in 3047, out 64, thinking 0 · 1648 ms

### 16. tool_call  (+24.943s)
`list_files` · 20 ms
**input**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d"
}
```
**output**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d",
  "files": [
    "examples/eks-auto-mode/main.tf",
    "examples/eks-auto-mode/outputs.tf",
    "examples/eks-auto-mode/variables.tf",
    "examples/eks-auto-mode/versions.tf",
    "examples/eks-capabilities/main.tf",
    "examples/eks-capabilities/outputs.tf",
    "examples/eks-capabilities/variables.tf",
    "examples/eks-capabilities/versions.tf",
    "examples/eks-hybrid-nodes/main.tf",
    "examples/eks-hybrid-nodes/outputs.tf",
    "examples/eks-hybrid-nodes/remote.tf",
    "examples/eks-hybrid-nodes/variables.tf",
    "examples/eks-hybrid-nodes/versions.tf",
    "examples/eks-managed-node-group/eks-al2023.tf",
    "examples/eks-managed-node-group/eks-bottlerocket.tf",
    "examples/eks-managed-node-group/main.tf",
    "examples/eks-managed-node-group/outputs.tf",
    "examples/eks-managed-node-group/variables.tf",
    "examples/eks-managed-node-group/versions.tf",
    "examples/karpenter/main.tf",
    "examples/karpenter/outputs.tf",
    "examples/karpenter/variables.tf",
    "examples/karpenter/versions.tf",
    "examples/self-managed-node-group/eks-al2023.tf",
    "examples/self-managed-node-group/eks-bottlerocket.tf",
    "examples/self-managed-node-group/main.tf",
    "examples/self-managed-node-group/outputs.tf",
    "examples/self-managed-node-group/variables.tf",
    "examples/self-managed-node-group/versions.tf",
    "main.tf",
    "modules/_user_data/main.tf",
    "modules/_user_data/outputs.tf",
    "modules/_user_data/variables.tf",
    "modules/_user_data/versions.tf",
    "modules/capability/main.tf",
    "modules/capability/outputs.tf",
    "modules/capability/variables.tf",
    "modules/capability/versions.tf",
    "modules/eks-managed-node-group/main.tf",
    "modules/eks-managed-node-group/migrations.tf",
    "modules/eks-managed-node-group/outputs.tf",
    "modules/eks-managed-node-group/variables.tf",
    "modules/eks-managed-node-group/versions.tf",
    "modules/fargate-profile/main.tf",
    "modules/fargate-profile/migrations.tf",
    "modules/fargate-profile/outputs.tf",
    "modules/fargate-profile/variables.tf",
    "modules/fargate-profile/versions.tf",
    "modules/hybrid-node-role/main.tf",
    "modules/hybrid-node-role/outputs.tf",
    "modules/hybrid-node-role/variables.tf",
    "modules/hybrid-node-role/versions.tf",
    "modules/karpenter/main.tf",
    "modules/karpenter/migrations.tf",
    "modules/karpenter/outputs.tf",
    "modules/karpenter/policy.tf",
    "modules/karpenter/variables.tf",
    "modules/karpenter/versions.tf",
    "modules/self-managed-node-group/main.tf",
    "modules/self-managed-node-group/migrations.tf",
    "modules/self-managed-node-group/outputs.tf",
    "modules/self-managed-node-group/variables.tf",
    "modules/self-managed-node-group/versions.tf",
    "node_groups.tf",
    "outputs.tf",
    "tests/eks-fargate-profile/main.tf",
    "tests/eks-fargate-profile/outputs.tf",
    "tests/eks-fargate-profile/variables.tf",
    "tests/eks-fargate-profile/versions.tf",
    "tests/eks-hybrid-nodes/main.tf",
    "tests/eks-hybrid-nodes/outputs.tf",
    "tests/eks-hybrid-nodes/variables.tf",
    "tests/eks-hybrid-nodes/versions.tf",
    "tests/eks-managed-node-group/main.tf",
    "tests/eks-managed-node-group/outputs.tf",
    "tests/eks-managed-node-group/variables.tf",
    "tests/eks-managed-node-group/versions.tf",
    "tests/self-managed-node-group/main.tf",
    "tests/self-managed-node-group/outputs.tf",
    "tests/self-managed-node-group/variables.tf",
    "tests/self-managed-node-group/versions.tf",
    "tests/user-data/main.tf",
    "tests/user-data/outputs.tf",
    "tests/user-data/variables.tf",
    "tests/user-data/versions.tf",
    "variables.tf",
    "versions.tf"
  ],
  "total": 87
}
```

### 17. model_call  (+27.258s)
tokens in 4103, out 68, thinking 0 · 2314 ms

### 18. tool_call  (+27.27s)
`read_file` · 11 ms
**input**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d/main.tf"
}
```
**output**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d/main.tf",
  "content": "data \"aws_partition\" \"current\" {\n  count = local.create ? 1 : 0\n}\ndata \"aws_caller_identity\" \"current\" {\n  count = local.create ? 1 : 0\n}\n\ndata \"aws_iam_session_context\" \"current\" {\n  count = local.create ? 1 : 0\n\n  # This data source provides information on the IAM source role of an STS assumed role\n  # For non-role ARNs, this data source simply passes the ARN through issuer ARN\n  # Ref https://github.com/terraform-aws-modules/terraform-aws-eks/issues/2327#issuecomment-1355581682\n  # Ref https://github.com/hashicorp/terraform-provider-aws/issues/28381\n  arn = try(data.aws_caller_identity.current[0].arn, \"\")\n}\n\nlocals {\n  create = var.create && var.putin_khuylo\n\n  account_id = try(data.aws_caller_identity.current[0].account_id, \"\")\n  partition  = try(data.aws_partition.current[0].partition, \"\")\n\n  role_arn = try(aws_iam_role.this[0].arn, var.iam_role_arn)\n\n  create_outposts_local_cluster = var.outpost_config != null\n  enable_encryption_config      = var.encryption_config != null && !local.create_outposts_local_cluster\n\n  create_auto_mode_iam_resources = try(var.compute_config.enabled, false) == true || var.create_auto_mode_iam_resources\n}\n\n################################################################################\n# Cluster\n################################################################################\n\nresource \"aws_eks_cluster\" \"this\" {\n  count = local.create ? 1 : 0\n\n  region = var.region\n\n  name                          = var.name\n  role_arn                      = local.role_arn\n  version                       = var.kubernetes_version\n  enabled_cluster_log_types     = var.enabled_log_types\n  deletion_protection           = var.deletion_protection\n  bootstrap_self_managed_addons = false\n  force_update_version          = var.force_update_version\n\n  access_config {\n    authentication_mode = var.authentication_mode\n\n    # See access entries below - this is a one time operation from the EKS API.\n    # Instead, we are hardcoding this to false and if users wish to achieve this\n    # same functionality, we will do that through an access entry which can be\n    # enabled or disabled at any time of their choosing using the variable\n    # var.enable_cluster_creator_admin_permissions\n    bootstrap_cluster_creator_admin_permissions = false\n  }\n\n  dynamic \"control_plane_scaling_config\" {\n    for_each = var.control_plane_scaling_config != null ? [var.control_plane_scaling_config] : []\n\n    content {\n      tier = control_plane_scaling_config.value.tier\n    }\n  }\n\n  dynamic \"compute_config\" {\n    for_each = var.compute_config != null ? [var.compute_config] : []\n\n    content {\n      enabled       = compute_config.value.enabled\n      node_pools    = compute_config.value.node_pools\n      node_role_arn = compute_config.value.node_pools != null ? try(aws_iam_role.eks_auto[0].arn, compute_config.value.node_role_arn) : null\n    }\n  }\n\n  vpc_config {\n    control_plane_egress_mode = var.control_plane_egress_mode\n    security_group_ids        = compact(distinct(concat(var.additional_security_group_ids, [local.security_group_id])))\n    subnet_ids                = coalescelist(var.control_plane_subnet_ids, var.subnet_ids)\n    endpoint_private_access   = var.endpoint_private_access\n    endpoint_public_access    = var.endpoint_public_access\n    public_access_cidrs       = var.endpoint_public_access_cidrs\n  }\n\n  dynamic \"kubernetes_network_config\" {\n    # Not valid on Outposts\n    for_each = local.create_outposts_local_cluster ? [] : [1]\n\n    content {\n      dynamic \"elastic_load_balancing\" {\n        for_each = var.compute_config != null ? [var.compute_config] : []\n\n        content {\n          enabled = elastic_load_balancing.value.enabled\n        }\n      }\n\n      ip_family         = var.ip_family\n      service_ipv4_cidr = var.service_ipv4_cidr\n      service_ipv6_cidr = var.service_ipv6_cidr\n    }\n  }\n\n  dynamic \"kube_scheduler_config\" {\n    for_each = var.kube_scheduler_config != null ? [var.kube_scheduler_config] : []\n\n    content {\n      dynamic \"node_resources_fit\" {\n        for_each = kube_scheduler_config.value.node_resources_fit != null ? [kube_scheduler_config.value.node_resources_fit] : []\n\n        content {\n          dynamic \"scoring_strategy\" {\n            for_each = node_resources_fit.value.scoring_strategy != null ? [node_resources_fit.value.scoring_strategy] : []\n\n            content {\n              type = scoring_strategy.value.type\n\n              dynamic \"resource\" {\n                for_each = scoring_strategy.value.resources != null ? scoring_strategy.value.resources : []\n\n                content {\n                  name   = resource.value.name\n                  weight = resource.value.weight\n                }\n              }\n            }\n          }\n        }\n      }\n    }\n  }\n\n  dynamic \"kube_controller_manager_config\" {\n    for_each = var.kube_controller_manager_config != null ? [var.kube_controller_manager_config] : []\n\n    content {\n      dynamic \"horizontal_pod_autoscaler_controller_config\" {\n        for_each = kube_controller_manager_config.value.horizontal_pod_autoscaler_controller_config != null ? [kube_controller_manager_config.value.horizontal_pod_autoscaler_controller_config] : []\n\n        content {\n          horizontal_pod_autoscaler_sync_period = horizontal_pod_autoscaler_controller_config.value.horizontal_pod_autoscaler_sync_period\n        }\n      }\n    }\n  }\n\n  dynamic \"kube_api_server_config\" {\n    for_each = var.kube_api_server_config != null ? [var.kube_api_server_config] : []\n\n    content {\n      event_ttl = kube_api_server_config.value.event_ttl\n\n      dynamic \"service_node_port_range\" {\n        for_each = kube_api_server_config.value.service_node_po
... [29736 more characters in log.jsonl]
```

### 19. model_call  (+29.918s)
tokens in 14500, out 74, thinking 0 · 2641 ms

### 20. tool_call  (+29.922s)
`list_files` · 2 ms
**input**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d/modules/self-managed-node-group"
}
```
**output**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d/modules/self-managed-node-group",
  "files": [
    "main.tf",
    "migrations.tf",
    "outputs.tf",
    "variables.tf",
    "versions.tf"
  ],
  "total": 5
}
```

### 21. model_call  (+32.763s)
tokens in 14652, out 78, thinking 0 · 2840 ms

### 22. tool_call  (+32.769s)
`read_file` · 6 ms
**input**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d/modules/self-managed-node-group/main.tf"
}
```
**output**
```
{
  "path": "modules/terraform-aws-modules__terraform-aws-eks/25c846a384bc66d16cc801d2f851431deb38de5d/modules/self-managed-node-group/main.tf",
  "content": "data \"aws_partition\" \"current\" {\n  count = var.create && var.partition == \"\" ? 1 : 0\n}\ndata \"aws_caller_identity\" \"current\" {\n  count = var.create && var.account_id == \"\" ? 1 : 0\n}\n\nlocals {\n  partition  = try(data.aws_partition.current[0].partition, var.partition)\n  account_id = try(data.aws_caller_identity.current[0].account_id, var.account_id)\n}\n\n################################################################################\n# AMI SSM Parameter\n################################################################################\n\nlocals {\n  # Just to ensure templating doesn't fail when values are not provided\n  ssm_kubernetes_version = var.kubernetes_version != null ? var.kubernetes_version : \"\"\n\n  # Map the AMI type to the respective SSM param path\n  ami_type_to_ssm_param = {\n    AL2_x86_64                      = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2/recommended/image_id\"\n    AL2_x86_64_GPU                  = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2-gpu/recommended/image_id\"\n    AL2_ARM_64                      = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2-arm64/recommended/image_id\"\n    BOTTLEROCKET_ARM_64             = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}/arm64/latest/image_id\"\n    BOTTLEROCKET_x86_64             = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}/x86_64/latest/image_id\"\n    BOTTLEROCKET_ARM_64_FIPS        = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}-fips/arm64/latest/image_id\"\n    BOTTLEROCKET_x86_64_FIPS        = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}-fips/x86_64/latest/image_id\"\n    BOTTLEROCKET_ARM_64_NVIDIA      = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}-nvidia/arm64/latest/image_id\"\n    BOTTLEROCKET_x86_64_NVIDIA      = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}-nvidia/x86_64/latest/image_id\"\n    BOTTLEROCKET_ARM_64_NVIDIA_FIPS = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}-nvidia-fips/arm64/latest/image_id\"\n    BOTTLEROCKET_x86_64_NVIDIA_FIPS = \"/aws/service/bottlerocket/aws-k8s-${local.ssm_kubernetes_version}-nvidia-fips/x86_64/latest/image_id\"\n    WINDOWS_CORE_2019_x86_64        = \"/aws/service/ami-windows-latest/Windows_Server-2019-English-Core-EKS_Optimized-${local.ssm_kubernetes_version}/image_id\"\n    WINDOWS_FULL_2019_x86_64        = \"/aws/service/ami-windows-latest/Windows_Server-2019-English-Full-EKS_Optimized-${local.ssm_kubernetes_version}/image_id\"\n    WINDOWS_CORE_2022_x86_64        = \"/aws/service/ami-windows-latest/Windows_Server-2022-English-Core-EKS_Optimized-${local.ssm_kubernetes_version}/image_id\"\n    WINDOWS_FULL_2022_x86_64        = \"/aws/service/ami-windows-latest/Windows_Server-2022-English-Full-EKS_Optimized-${local.ssm_kubernetes_version}/image_id\"\n    WINDOWS_CORE_2025_x86_64        = \"/aws/service/ami-windows-latest/Windows_Server-2025-English-Core-EKS_Optimized-${local.ssm_kubernetes_version}/image_id\"\n    WINDOWS_FULL_2025_x86_64        = \"/aws/service/ami-windows-latest/Windows_Server-2025-English-Full-EKS_Optimized-${local.ssm_kubernetes_version}/image_id\"\n    AL2023_x86_64_STANDARD          = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2023/x86_64/standard/recommended/image_id\"\n    AL2023_ARM_64_STANDARD          = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2023/arm64/standard/recommended/image_id\"\n    AL2023_x86_64_NEURON            = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2023/x86_64/neuron/recommended/image_id\"\n    AL2023_x86_64_NVIDIA            = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2023/x86_64/nvidia/recommended/image_id\"\n    AL2023_ARM_64_NVIDIA            = \"/aws/service/eks/optimized-ami/${local.ssm_kubernetes_version}/amazon-linux-2023/arm64/nvidia/recommended/image_id\"\n  }\n}\n\ndata \"aws_ssm_parameter\" \"ami\" {\n  # only pull the ami if we're creating the resource AND we're not already using a custom ami\n  count = var.create && var.ami_id == \"\" ? 1 : 0\n\n  region = var.region\n\n  name = local.ami_type_to_ssm_param[var.ami_type]\n}\n\n################################################################################\n# User Data\n################################################################################\n\nmodule \"user_data\" {\n  source = \"../_user_data\"\n\n  create                    = var.create\n  ami_type                  = var.ami_type\n  is_eks_managed_node_group = false\n\n  cluster_name               = var.cluster_name\n  cluster_endpoint           = var.cluster_endpoint\n  cluster_auth_base64        = var.cluster_auth_base64\n  cluster_ip_family          = var.cluster_ip_family\n  cluster_service_cidr       = var.cluster_service_cidr\n  additional_cluster_dns_ips = var.additional_cluster_dns_ips\n\n  enable_bootstrap_user_data = true\n  pre_bootstrap_user_data    = var.pre_bootstrap_user_data\n  post_bootstrap_user_data   = var.post_bootstrap_user_data\n  bootstrap_extra_args       = var.bootstrap_extra_args\n  user_data_template_path    = var.user_data_template_path\n\n  cloudinit_pre_nodeadm  = var.cloudinit_pre_nodeadm\n  cloudinit_post_nodeadm = var.cloudinit_post_nodeadm\n}\n\n################################################################################\n# EFA Support\n################################################################################\n\ndata \"aws_ec2_instance_type\" \"this\" {\n  count = local.enable_efa_support ? 1 : 0\n\n  region = var.region\n\n  instance_type = var.instance_type\n}\n\nlocals
... [35415 more characters in log.jsonl]
```

### 23. model_call  (+37.211s)
tokens in 25729, out 76, thinking 0 · 4437 ms

### 24. tool_call  (+37.479s)
`query_prices` · 267 ms
**input**
```
{
  "region": "eu-west-1",
  "sql": "SELECT sku, product_family, price_description, unit, price_per_unit, instance_type FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEKS' AND product_family = 'Serverless'"
}
```
**output**
```
{
  "columns": [
    "sku",
    "product_family",
    "price_description",
    "unit",
    "price_per_unit",
    "instance_type"
  ],
  "rows": [],
  "truncated": false
}
```

### 25. model_call  (+41.279s)
tokens in 25821, out 58, thinking 0 · 3800 ms

### 26. tool_call  (+41.308s)
`query_prices` · 29 ms
**input**
```
{
  "region": "eu-west-1",
  "sql": "SELECT DISTINCT service FROM prices WHERE region = 'eu-west-1' AND (price_description LIKE '%EKS%' OR service LIKE '%EKS%')"
}
```
**output**
```
{
  "columns": [
    "service"
  ],
  "rows": [
    [
      "AmazonEKS"
    ]
  ],
  "truncated": false
}
```

### 27. model_call  (+45.447s)
tokens in 25883, out 63, thinking 0 · 4138 ms

### 28. tool_call  (+45.454s)
`query_prices` · 6 ms
**input**
```
{
  "region": "eu-west-1",
  "sql": "SELECT sku, product_family, price_description, unit, price_per_unit FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEKS'"
}
```
**output**
```
{
  "columns": [
    "sku",
    "product_family",
    "price_description",
    "unit",
    "price_per_unit"
  ],
  "rows": [
    [
      "227N2897YU8GE686",
      "Compute",
      "$0.29244 per hour for EKS Auto Mode management of d3.4xlarge in EU (Ireland)",
      "hours",
      0.29244
    ],
    [
      "237FV7MBDNAN6C8Q",
      "Compute",
      "$0.05663 per hour for EKS Auto Mode management of m8i.2xlarge in EU (Ireland)",
      "hours",
      0.05663
    ],
    [
      "23CPXJHQN884SBK6",
      "Compute",
      "$3.84144 per hour for EKS Auto Mode management of x2iedn.32xlarge in EU (Ireland)",
      "hours",
      3.84144
    ],
    [
      "23MB2AGUWPCDYT7S",
      "Compute",
      "$0.0222 per hour for EKS Auto Mode management of r3.large in EU (Ireland)",
      "hours",
      0.0222
    ],
    [
      "23VZ57RMYDKEN6UX",
      "Compute",
      "$0.29518 per hour for EKS Auto Mode management of inf2.8xlarge in EU (Ireland)",
      "hours",
      0.29518
    ],
    [
      "24J87AHBDHB32PXA",
      "Compute",
      "$0.00976 per hour for EKS Auto Mode management of m8gb.medium in EU (Ireland)",
      "hours",
      0.00976
    ],
    [
      "24M3J7W974RJTRP6",
      "Compute",
      "$1.50060 per hour for EKS Auto Mode management of r6in.metal in EU (Ireland)",
      "hours",
      1.5006
    ],
    [
      "259XQAKVHQKKMNUE",
      "Compute",
      "$0.7594 per hour for EKS Auto Mode management of r8g.24xlarge in EU (Ireland)",
      "hours",
      0.7594
    ],
    [
      "26E37DW6FDR32KDJ",
      "Compute",
      "$1.41926 per hour for EKS Auto Mode management of r8id.32xlarge in EU (Ireland)",
      "hours",
      1.41926
    ],
    [
      "299VUP72XTPDGE65",
      "Compute",
      "$0.02561 per hour for EKS Auto Mode management of m8idn.large in EU (Ireland)",
      "hours",
      0.02561
    ],
    [
      "2B73EAKF4TA9HYDX",
      "Compute",
      "$0.01046 per hour for EKS Auto Mode management of c6gd.large in EU (Ireland)",
      "hours",
      0.01046
    ],
    [
      "2BQ7VRTVK2GVVRQT",
      "Compute",
      "$0.36979 per hour for EKS Auto Mode management of m6a.16xlarge in EU (Ireland)",
      "hours",
      0.36979
    ],
    [
      "2BYBGUG3F37UFQJ7",
      "Compute",
      "$3.84144 per hour for EKS Auto Mode management of x2iedn.metal in EU (Ireland)",
      "hours",
      3.84144
    ],
    [
      "2C5CUX6DVT8WEKZP",
      "Compute",
      "$0.10987 per hour for EKS Auto Mode management of c6id.4xlarge in EU (Ireland)",
      "hours",
      0.10987
    ],
    [
      "2CJBCB92DWXRH6MW",
      "Compute",
      "$1.48147 per hour for EKS Auto Mode management of m8gd.metal-48xl in EU (Ireland)",
      "hours",
      1.48147
    ],
    [
      "2CTYRRNQAVVZSYGP",
      "Compute",
      "$0.02808 per hour for EKS Auto Mode management of x8g.large in EU (Ireland)",
      "hours",
      0.02808
    ],
    [
      "2D83AJ49U9X8DGKC",
      "Compute",
      "$0.01094 per hour for EKS Auto Mode management of t3.large in EU (Ireland)",
      "hours",
      0.01094
    ],
    [
      "2JZJWWSKYPWCQ86D",
      "Compute",
      "$1.10316 per hour for EKS Auto Mode management of c7i.metal-48xl in EU (Ireland)",
      "hours",
      1.10316
    ],
    [
      "2M4BKC9ZB5NYC754",
      "Compute",
      "$1.48838 per hour for EKS Auto Mode management of m7a.metal-48xl in EU (Ireland)",
      "hours",
      1.48838
    ],
    [
      "2NE4K95FFAD9DHFU",
      "Compute",
      "$0.031622 per Argo CD Capability Hour in EU (Ireland)",
      "Hours",
      0.031622
    ],
    [
      "2NMFUMFC59QBSV75",
      "Compute",
      "$0.04008 per hour for EKS Auto Mode management of r5n.xlarge in EU (Ireland)",
      "hours",
      0.04008
    ],
    [
      "2NWEV6U5RETFBMTT",
      "Compute",
      "$0.76800 per hour for EKS Auto Mode management of x2gd.metal in EU (Ireland)",
      "hours",
      0.768
    ],
    [
      "2PBNTVXEAD65AFPP",
      "Compute",
      "$1.45306 per hour for EKS Auto Mode management of i4i.32xlarge in EU (Ireland)",
      "hours",
      1.45306
    ],
    [
      "2QJFSPSGY4RPCCYD",
      "Compute",
      "$0.00694 per hour for EKS Auto Mode management of c8a.medium in EU (Ireland)",
      "hours",
      0.00694
    ],
    [
      "2RH4CC759X4QTS3N",
      "Compute",
      "$0.10272 per hour for EKS Auto Mode management of m5.4xlarge in EU (Ireland)",
      "hours",
      0.10272
    ],
    [
      "2SY8GT3M7KVYPPXR",
      "Compute",
      "$2.71803 per hour for EKS Auto Mode management of m8i.metal-96xl in EU (Ireland)",
      "hours",
      2.71803
    ],
    [
      "2VMK83XAH6C5MFS2",
      "Compute",
      "$0.85277 per hour for EKS Auto Mode management of r7i.24xlarge in EU (Ireland)",
      "hours",
      0.85277
    ],
    [
      "2WDA4ECF76KSNBYV",
      "Compute",
      "$0.15864 per hour for EKS Auto Mode management of p3.2xlarge in EU (Ireland)",
      "hours",
      0.15864
    ],
    [
      "2WFYQ5XHVVE9QWRJ",
      "Compute",
      "$0.05532 per hour for EKS Auto Mode management of a1.metal in EU (Ireland)",
      "hours",
      0.05532
    ],
    [
      "2WN37YFTFMC7CXPB",
      "Compute",
      "$3.35301 per hour for EKS Auto Mode management of m8id.metal-96xl in EU (Ireland)",
      "hours",
      3.35301
    ],
    [
      "2WPR7AB6VGBMWEXJ",
      "Compute",
      "$0.90601 per hour for EKS Auto Mode management of m8i.32xlarge in EU (Ireland)",
      "hours",
      0.90601
    ],
    [
      "2ZXAR4H6S72W3BYG",
      "Compute",
      "$0.35021 per hour for EKS Auto Mode management of c6i.16xlarge in EU (Ireland)",
      "hours",
      0.35021
    ],
    [
      "32ESM3BCZMFXNP8K",
      "Compute",
      "$0.61632 per hour for EKS Auto Mode management of m6i.24xlarge in EU (Ireland)",
      "hours",
      0.61632
    ],
    [
      "347G2YD74VC9R2JW",
      "Compute",
      "$0.02269 per hour for EKS Auto Mode management of i8g.large in EU (Ireland)",
      "hours",
      0.02269
    ],
    [
      "36MZX8R97Z4FNC42",
      "Comput
... [1018 more characters in log.jsonl]
```

### 29. model_call  (+49.668s)
tokens in 27927, out 65, thinking 0 · 4212 ms

### 30. tool_call  (+49.676s)
`query_prices` · 7 ms
**input**
```
{
  "region": "eu-west-1",
  "sql": "SELECT sku, price_description, price_per_unit FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEKS' AND price_description LIKE '%cluster%'"
}
```
**output**
```
{
  "columns": [
    "sku",
    "price_description",
    "price_per_unit"
  ],
  "rows": [
    [
      "HYMNGN7MKVJ8Y4HA",
      "Amazon EKS cluster usage in EU (Ireland)",
      0.1
    ],
    [
      "KJBHFKGT8Q7XZ5SS",
      "Amazon EKS local cluster usage on AWS Outposts",
      0.1
    ]
  ],
  "truncated": false
}
```

### 31. model_call  (+55.703s)
tokens in 28049, out 66, thinking 0 · 6026 ms

### 32. tool_call  (+55.716s)
`query_prices` · 12 ms
**input**
```
{
  "region": "eu-west-1",
  "sql": "SELECT sku, price_description, price_per_unit FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEC2' AND product_family = 'NAT Gateway'"
}
```
**output**
```
{
  "columns": [
    "sku",
    "price_description",
    "price_per_unit"
  ],
  "rows": [
    [
      "276592K4KASVHCFV",
      "$0.048 per GB data processed by Regional NAT Gateways (CloudWANS2SVPN)",
      0.048
    ],
    [
      "6BR55UFW99NPUN2B",
      "$0.048 per Regional NAT Gateway Hour (CloudWANS2SVPN)",
      0.048
    ],
    [
      "89BN2F7QSUV4CSKT",
      "$0.048 per GB data processed by Regional NAT Gateways (CloudWANDirectConnect)",
      0.048
    ],
    [
      "9F25CQRR8AA58QZS",
      "$0.00 per GB Data Processed by NAT Gateways with Provisioned Bandwidth",
      0.0
    ],
    [
      "AVQ7WERG9GYTK6BD",
      "$1.164 per Gbps-hour of NAT Gateways with Provisioned Bandwidth",
      1.164
    ],
    [
      "BDF4D85UFCDYFE4B",
      "$0.048 per GB data processed by Regional NAT Gateways (TransitGatewayConnect)",
      0.048
    ],
    [
      "BSAG6PPY4VQEWKER",
      "$0.048 per Regional NAT Gateway Hour (TransitGatewayPeering)",
      0.048
    ],
    [
      "CAKAQJQW93UM28MW",
      "$0.048 per Regional NAT Gateway Hour (CloudWANVPC)",
      0.048
    ],
    [
      "DTH8595YVPFXV226",
      "$0.048 per GB Data Processed by NAT Gateways",
      0.048
    ],
    [
      "EQKFCWWHPDRFVY6T",
      "Hourly charge for Regional NAT Gateways",
      0.048
    ],
    [
      "F53XWCG52FC2MXRK",
      "$0.048 per GB data processed by Regional NAT Gateways (TransitGatewayConcentratorVPN)",
      0.048
    ],
    [
      "FQBNSERT9N2MJVGK",
      "$0.048 per Regional NAT Gateway Hour (TransitGatewayVPC)",
      0.048
    ],
    [
      "G3HSZNPZN9T3H4HT",
      "$0.048 per Regional NAT Gateway Hour (CloudWANDirectConnect)",
      0.048
    ],
    [
      "G9QSMT24XE4V9RHX",
      "$0.048 per GB data processed by Regional NAT Gateways (CloudWANConnect)",
      0.048
    ],
    [
      "HCU4J3HHBJQJXPHD",
      "$0.048 per Regional NAT Gateway Hour (TransitGatewayDirectConnect)",
      0.048
    ],
    [
      "KCZVASEB9J5HDKHZ",
      "$0.048 per GB data processed by Regional NAT Gateways (CloudWANVPC)",
      0.048
    ],
    [
      "KFNSSCHWD43WZK2R",
      "$0.048 per NAT Gateway Hour",
      0.048
    ],
    [
      "KTXP9H7Y8GC48XYT",
      "$0.048 per Regional NAT Gateway Hour (TransitGatewayConcentratorVPN)",
      0.048
    ],
    [
      "KVFN5SN5J9YR4W9M",
      "$0.048 per Regional NAT Gateway Hour (TransitGatewayVPN)",
      0.048
    ],
    [
      "PUCGJYZNHM66DVBV",
      "$0.048 per Regional NAT Gateway Hour (CloudWANConnect)",
      0.048
    ],
    [
      "QM5FKFTVYKK63C3T",
      "$0.048 per GB data processed by Regional NAT Gateways (TransitGatewayVPN)",
      0.048
    ],
    [
      "SCVPQWR4PN8NY9DD",
      "Charge for per GB data processed by NAT Gateways",
      0.048
    ],
    [
      "SQZUA34XBZRT5PFQ",
      "$0.048 per GB data processed by Regional NAT Gateways (TransitGatewayDirectConnect)",
      0.048
    ],
    [
      "TCJKYTKJFYAJGX54",
      "$0.048 per GB data processed by Regional NAT Gateways (TransitGatewayVPC)",
      0.048
    ],
    [
      "XG2TKV28EEPR4G5A",
      "$0.048 per Regional NAT Gateway Hour (TransitGatewayConnect)",
      0.048
    ],
    [
      "YMKKZHCXXTD3SE3U",
      "$0.048 per GB data processed by Regional NAT Gateways (TransitGatewayPeering)",
      0.048
    ]
  ],
  "truncated": false
}
```

### 33. model_call  (+59.319s)
tokens in 29006, out 92, thinking 0 · 3602 ms

### 34. tool_call  (+59.333s)
`query_prices` · 14 ms
**input**
```
{
  "sql": "SELECT sku, price_description, price_per_unit FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEC2' AND product_family = 'Compute Instance' AND instance_type = 'm6i.large' AND tenancy = 'Shared' AND operating_system = 'Linux'",
  "region": "eu-west-1"
}
```
**output**
```
{
  "columns": [
    "sku",
    "price_description",
    "price_per_unit"
  ],
  "rows": [
    [
      "5QWHDEFKQZD34G26",
      "$0.587 per Unused Reservation Linux with SQL Std m6i.large Instance Hour",
      0.587
    ],
    [
      "6KDB8TQJQVYBCKQU",
      "$0.107 per Unused Reservation Linux m6i.large Instance Hour",
      0.107
    ],
    [
      "9N9AE6BK2ARMJAAW",
      "$0.00 per Reservation Linux m6i.large Instance Hour",
      0.0
    ],
    [
      "N4GFWDESRDPPYJ8N",
      "$0.107 per On Demand Linux m6i.large Instance Hour",
      0.107
    ],
    [
      "PU4FXN4TPSSAW733",
      "$0.00 per Reservation Linux with SQL Web m6i.large Instance Hour",
      0.0
    ],
    [
      "SJEKTFMCPSE9VFBP",
      "$0.00 per Reservation Linux with SQL Std m6i.large Instance Hour",
      0.0
    ],
    [
      "T7CEJWGCJB33DBEF",
      "$0.1746 per Unused Reservation Linux with SQL Web m6i.large Instance Hour",
      0.1746
    ],
    [
      "T7SHJF88B2N79CYX",
      "$0.587 per On Demand Linux with SQL Std m6i.large Instance Hour",
      0.587
    ],
    [
      "Z6RWMTD42VH4U3EY",
      "$0.1746 per On Demand Linux with SQL Web m6i.large Instance Hour",
      0.1746
    ]
  ],
  "truncated": false
}
```

### 35. model_call  (+68.127s)
tokens in 29411, out 76, thinking 0 · 8793 ms

### 36. tool_call  (+68.135s)
`query_prices` · 8 ms
**input**
```
{
  "sql": "SELECT sku, price_description, price_per_unit FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEC2' AND product_family = 'Storage' AND volume_api_name = 'gp2'",
  "region": "eu-west-1"
}
```
**output**
```
{
  "columns": [
    "sku",
    "price_description",
    "price_per_unit"
  ],
  "rows": [
    [
      "GDX844Q9TQAG2YZ2",
      "$0.11 per GB-month of General Purpose SSD (gp2) provisioned storage - EU (Ireland)",
      0.11
    ]
  ],
  "truncated": false
}
```

### 37. model_call  (+75.945s)
tokens in 29537, out 76, thinking 0 · 7809 ms

### 38. tool_call  (+75.958s)
`query_prices` · 12 ms
**input**
```
{
  "sql": "SELECT sku, price_description, price_per_unit FROM prices WHERE region = 'eu-west-1' AND service = 'AmazonEC2' AND product_family = 'Storage' AND volume_api_name = 'gp3'",
  "region": "eu-west-1"
}
```
**output**
```
{
  "columns": [
    "sku",
    "price_description",
    "price_per_unit"
  ],
  "rows": [
    [
      "TXACT7E3PV6ZX2NM",
      "$0.088 per GB-month of General Purpose (gp3) provisioned storage - EU (Ireland)",
      0.088
    ],
    [
      "WK3SHDTNU5Q7T4WX",
      "$0.1760 per GB-month of General Purpose (gp3) with multi-az-1 configuration provisioned storage - EU (Ireland)",
      0.176
    ]
  ],
  "truncated": false
}
```

### 39. model_call  (+84.483s)
tokens in 29711, out 670, thinking 0 · 8524 ms

### 40. tool_call  (+84.502s)
`submit_estimate` · 18 ms
**input**
```
{
  "region": "eu-west-1",
  "lines": [
    {
      "description": "Amazon EKS cluster usage - eks_al2023",
      "resource": "module.eks_al2023.aws_eks_cluster.this[0]",
      "sku": "HYMNGN7MKVJ8Y4HA",
      "quantity": 730
    },
    {
      "resource": "module.eks_bottlerocket.aws_eks_cluster.this[0]",
      "sku": "HYMNGN7MKVJ8Y4HA",
      "quantity": 730,
      "description": "Amazon EKS cluster usage - eks_bottlerocket"
    },
    {
      "sku": "KFNSSCHWD43WZK2R",
      "resource": "module.vpc.aws_nat_gateway.this[0]",
      "quantity": 730,
      "description": "NAT Gateway hourly charge"
    },
    {
      "sku": "N4GFWDESRDPPYJ8N",
      "description": "m6i.large instance hour - eks_al2023 example node group",
      "quantity": 1460,
      "resource": "module.eks_al2023.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]"
    },
    {
      "resource": "module.eks_bottlerocket.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "sku": "N4GFWDESRDPPYJ8N",
      "description": "m6i.large instance hour - eks_bottlerocket example node group",
      "quantity": 1460
    },
    {
      "description": "EBS gp2 storage (8 GB per instance) - eks_al2023 example node group",
      "resource": "module.eks_al2023.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "sku": "GDX844Q9TQAG2YZ2",
      "quantity": 16
    },
    {
      "resource": "module.eks_bottlerocket.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "description": "EBS gp2 storage (8 GB per instance) - eks_bottlerocket example node group",
      "sku": "GDX844Q9TQAG2YZ2",
      "quantity": 16
    }
  ],
  "usage_based": [
    "module.vpc.aws_nat_gateway.this[0] (data processed)"
  ],
  "assumptions": [
    "Region is eu-west-1.",
    "Each EKS cluster runs continuously for 730 hours per month.",
    "Each self-managed node group runs 2 instances of m6i.large continuously for 730 hours per month (min_size = 2, desired_size = 2).",
    "Default root volume is 8 GB gp2 per instance.",
    "NAT Gateway is usage-based for data processed, but its hourly charge is fixed and included."
  ]
}
```
**output**
```
{
  "accepted": true,
  "total_monthly_usd": 497.0,
  "lines": 7
}
```

## Final output
```
{
  "run_id": "v1r-r3-eks-self-managed-ng",
  "status": "ok",
  "region": "eu-west-1",
  "lines": [
    {
      "resource": "module.eks_al2023.aws_eks_cluster.this[0]",
      "description": "Amazon EKS cluster usage - eks_al2023",
      "sku": "HYMNGN7MKVJ8Y4HA",
      "unit": "Hours",
      "unit_price": 0.1,
      "price_description": "Amazon EKS cluster usage in EU (Ireland)",
      "quantity": 730.0,
      "monthly_usd": 73.0
    },
    {
      "resource": "module.eks_bottlerocket.aws_eks_cluster.this[0]",
      "description": "Amazon EKS cluster usage - eks_bottlerocket",
      "sku": "HYMNGN7MKVJ8Y4HA",
      "unit": "Hours",
      "unit_price": 0.1,
      "price_description": "Amazon EKS cluster usage in EU (Ireland)",
      "quantity": 730.0,
      "monthly_usd": 73.0
    },
    {
      "resource": "module.vpc.aws_nat_gateway.this[0]",
      "description": "NAT Gateway hourly charge",
      "sku": "KFNSSCHWD43WZK2R",
      "unit": "Hrs",
      "unit_price": 0.048,
      "price_description": "$0.048 per NAT Gateway Hour",
      "quantity": 730.0,
      "monthly_usd": 35.04
    },
    {
      "resource": "module.eks_al2023.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "description": "m6i.large instance hour - eks_al2023 example node group",
      "sku": "N4GFWDESRDPPYJ8N",
      "unit": "Hrs",
      "unit_price": 0.107,
      "price_description": "$0.107 per On Demand Linux m6i.large Instance Hour",
      "quantity": 1460.0,
      "monthly_usd": 156.22
    },
    {
      "resource": "module.eks_bottlerocket.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "description": "m6i.large instance hour - eks_bottlerocket example node group",
      "sku": "N4GFWDESRDPPYJ8N",
      "unit": "Hrs",
      "unit_price": 0.107,
      "price_description": "$0.107 per On Demand Linux m6i.large Instance Hour",
      "quantity": 1460.0,
      "monthly_usd": 156.22
    },
    {
      "resource": "module.eks_al2023.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "description": "EBS gp2 storage (8 GB per instance) - eks_al2023 example node group",
      "sku": "GDX844Q9TQAG2YZ2",
      "unit": "GB-Mo",
      "unit_price": 0.11,
      "price_description": "$0.11 per GB-month of General Purpose SSD (gp2) provisioned storage - EU (Ireland)",
      "quantity": 16.0,
      "monthly_usd": 1.76
    },
    {
      "resource": "module.eks_bottlerocket.module.self_managed_node_group[\"example\"].aws_autoscaling_group.this[0]",
      "description": "EBS gp2 storage (8 GB per instance) - eks_bottlerocket example node group",
      "sku": "GDX844Q9TQAG2YZ2",
      "unit": "GB-Mo",
      "unit_price": 0.11,
      "price_description": "$0.11 per GB-month of General Purpose SSD (gp2) provisioned storage - EU (Ireland)",
      "quantity": 16.0,
      "monthly_usd": 1.76
    }
  ],
  "total_monthly_usd": 497.0,
  "usage_based": [
    "module.vpc.aws_nat_gateway.this[0] (data processed)"
  ],
  "assumptions": [
    "Region is eu-west-1.",
    "Each EKS cluster runs continuously for 730 hours per month.",
    "Each self-managed node group runs 2 instances of m6i.large continuously for 730 hours per month (min_size = 2, desired_size = 2).",
    "Default root volume is 8 GB gp2 per instance.",
    "NAT Gateway is usage-based for data processed, but its hourly charge is fixed and included."
  ]
}
```

## Cost of this run
```
{
  "t": 84.503,
  "seconds": 84.5,
  "tokens": 301631,
  "input": 299779,
  "output": 1852,
  "thinking": 0,
  "usd": 0.0279,
  "model_calls": 19,
  "tool_calls": 19
}
```
