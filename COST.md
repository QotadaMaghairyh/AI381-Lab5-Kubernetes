# AI381 Lab 5 · Monthly AKS estimate

**$328.39 baseline · $330.64 busier month** in USD, East US, pay-as-you-go, before tax. Rates retrieved 2026-12-18. These are planning estimates for a nonproduction equivalent of the lab. No Azure resources were created or benchmarked.

## What the lab measured

- [Deployment](deploy/deployment.yaml) requests 200m CPU and 256 MiB per replica, with limits of 1 CPU and 512 MiB. The [HPA](deploy/hpa.yaml) targets 60% of requested CPU, or 120m per pod. Phase 4 observed 2 → 6 → 2 replicas. Aggregate requests rose from 0.4 CPU and 512 MiB to 1.2 CPU and 1,536 MiB.
- Phase 4 sampled 257–279m per API pod at six replicas. Node CPU reached 2,097m. The Minikube container reached 4.052 GiB during that run. Final node usage was 235m and 3,692 MiB. These are separate samples on a local cluster.
- Phase 3 measured 61m and 730 MiB across monitoring pods. This stack is already included in the cluster footprint. [Helm values](monitoring/values.yaml) configure 15-second API scrapes and two days of Prometheus retention.

## Capacity and traffic assumptions

East US gives a single US pricing reference for a hypothetical colocated client. Actual user geography, latency, quota and data residency need review. Use one single-zone Linux [system pool](https://learn.microsoft.com/en-us/azure/aks/use-system-pools) shared with the lab workloads, with two [Standard_D4as_v5 nodes](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/dasv5-series?tabs=sizebasic) at 4 vCPU and 16 GiB each. Two meets the system pool minimum. Non-burstable CPUs accommodate sustained inference. The 8 vCPU and 32 GiB gross capacity leaves room for AKS reservations, per-node agents, Traefik, Argo CD Core, monitoring and rolling replacements. The series has no temporary disk, so price a [128 GiB P10](https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types) managed OS disk per node.

Run both nodes for 365 × 24 / 12 = 730 hours. Assume the baseline stays at two replicas. A busier month has 120 hours at six replicas (6 hours × 20 days) and 610 hours at two. At the observed CPU use the existing pool plausibly handles both. HPA adds pods without adding VM hours. Verify allocatable capacity and scheduling under AKS load before relying on this sizing, especially during failures.

Keep predictions, dashboards and scraping inside the same VNet and zone. Assume an existing private client, ClusterIP services and no Azure load balancer. Use one dedicated Standard [user-assigned NAT gateway](https://learn.microsoft.com/en-us/azure/aks/egress-outboundtype) with one static IPv4 for outbound connections only. Budget 10 GB outbound and 20 GB return for Git, updates and image pulls. Allow 30 GB out and 50 GB return in a busier month with more updates and artifact transfers. These are independent allowances. If only internal predictions increase, the estimate stays at $328.39.

## Monthly calculation

Links on billable rows open the filtered [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices). Select USD Consumption, East US except the commercial Global NAT meters. Exclude Spot, Windows, low-priority, Cloud Services and government variants.

| Component | Unit price and calculation | Baseline USD | Busy USD |
|---|---|---:|---:|
| [VMs][vm] | Virtual Machines Dasv5 Series, D4as v5, 2 × 730 h × $0.172/h | 251.12 | 251.12 |
| [AKS Free](https://azure.microsoft.com/en-us/pricing/details/kubernetes-service/) | 1 cluster × 730 h × $0/h, no control-plane SLA | 0.00 | 0.00 |
| [OS disks][disk] | Premium SSD Managed Disks, P10 LRS, 2 × $19.71/month | 39.42 | 39.42 |
| [Standard Gateway][nat] | 730 h × $0.045/h | 32.85 | 32.85 |
| [Standard IPv4 Static Public IP][ip] | 730 h × $0.005/h | 3.65 | 3.65 |
| [NAT data processed][nat] | (out + return) × $0.045/GB, 30 or 80 GB | 1.35 | 3.60 |
| [Internet bandwidth][egress] | Microsoft global network, inbound free, max(out − 100, 0) × $0.087/GB within the next tier | 0.00 | 0.00 |
| Monitoring | Self-hosted kube-prometheus-stack 96.5.0 including Grafana and Alertmanager, no paid ingestion or separate volumes | 0.00 | 0.00 |
| [GHCR](https://docs.github.com/en/billing/concepts/product-billing/github-packages) | Existing container image storage and transfer currently free, no ACR | 0.00 | 0.00 |
| **Total** | **$327.04 fixed + NAT processing + billable internet egress** | **328.39** | **330.64** |

[NAT processing](https://azure.microsoft.com/en-us/pricing/details/azure-nat-gateway/) covers both directions of outbound connections. [Internet egress](https://azure.microsoft.com/en-us/pricing/details/bandwidth/) is a separate charge. Assume the full 100 GB monthly allowance remains available. At 150 GB out and 50 GB return the total would be $327.04 + $9.00 + $4.35 = **$340.39**.

## Controls and exclusions

- A third full-month node adds 730 × $0.172 + $19.71 = **$145.27** before traffic. Keep two for the lab and measure pending pods before expanding. Production would warrant separate pools, zone redundancy and a control-plane SLA. The application SLO alone provides no infrastructure guarantee.
- Stop compute during unused lab hours if downtime is acceptable. Budget for retained disks, NAT and IP while allocated. Cache images to reduce repeated transfers, with an explicit refresh policy for security updates.
- Short retention on node storage can lose metrics on replacement. Price durable volumes, backups or managed monitoring separately if required. Excludes VPN, peering, private endpoints, dedicated client infrastructure, cross-region transfers, upgrade surge hours, paid support, CI minutes, reservations, credits and taxes. Confirm actual traffic, storage growth and subscription pricing before budgeting.

[vm]: https://prices.azure.com/api/retail/prices?%24filter=armRegionName+eq+%27eastus%27+and+priceType+eq+%27Consumption%27+and+serviceName+eq+%27Virtual+Machines%27+and+armSkuName+eq+%27Standard_D4as_v5%27
[disk]: https://prices.azure.com/api/retail/prices?%24filter=armRegionName+eq+%27eastus%27+and+priceType+eq+%27Consumption%27+and+serviceName+eq+%27Storage%27+and+meterName+eq+%27P10+LRS+Disk%27
[nat]: https://prices.azure.com/api/retail/prices?%24filter=priceType+eq+%27Consumption%27+and+contains%28productName%2C+%27NAT+Gateway%27%29
[ip]: https://prices.azure.com/api/retail/prices?%24filter=armRegionName+eq+%27eastus%27+and+priceType+eq+%27Consumption%27+and+serviceName+eq+%27Virtual+Network%27+and+contains%28meterName%2C+%27IPv4%27%29
[egress]: https://prices.azure.com/api/retail/prices?%24filter=armRegionName+eq+%27eastus%27+and+priceType+eq+%27Consumption%27+and+serviceName+eq+%27Bandwidth%27
