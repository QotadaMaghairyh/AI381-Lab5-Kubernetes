# AI381 Lab 5 · Kubernetes, GitOps and observability

This project uses the **official AI381 Lab 5 starter** for the churn model, training data and FastAPI service. The lab runs two to six replicas on Minikube. Traefik routes private traffic through the Kubernetes Gateway API. Argo CD Core reconciles the application from Git. Helm manages monitoring separately.

## Set up or resume the lab

Use a 4 CPU, 16 GiB Codespace with Docker, Minikube, kubectl, Helm and Python 3.12. Run commands from the repository root. The published GHCR image allows deployment without a local training run or build.

1. Check `minikube status`. Run this command only for a new or stopped profile.

   ```bash
   minikube start -p minikube --driver=docker --cpus=3 --memory=8192
   docker exec minikube nproc
   docker exec minikube cat /sys/fs/cgroup/memory.max
   ```

   On the lab host the CPU quota was unavailable. If all four CPUs (0–3) remain available, use `docker update --cpuset-cpus=0-2 minikube` and verify three CPUs and 8589934592 bytes.

2. On a new cluster follow [deployment and GitOps](deploy/README.md) for metrics-server, Gateway API CRDs, Traefik, the application and Argo CD Core. The [Application](argocd/churn-api.yaml) tracks this repository's main branch. For a fork, change both repository URLs and the [image](deploy/deployment.yaml) to your own published package first.
3. Install [monitoring](monitoring/README.md) with the pinned chart and [four-panel dashboard](monitoring/churn-api.json). Keep forwarded ports **Private**. On a restart skip installation and wait for probes, scrapes and CPU samples to recover.

## Check the live application

```bash
kubectl --context minikube rollout status deployment/churn-api --timeout=180s
kubectl --context minikube get pods,svc,hpa,gateway,httproute
kubectl --context minikube -n argocd get application churn-api
kubectl --context minikube -n gateway-system port-forward --address 127.0.0.1 svc/traefik 18080:8000
```

From another terminal, send a sample through the Gateway. Stop the forward with Ctrl+C afterward.

```bash
curl -fsS -H 'Host: churn.test' http://127.0.0.1:18080/health
curl -fsS -H 'Host: churn.test' -H 'Content-Type: application/json' --data @sample_request.json http://127.0.0.1:18080/predict
curl -fsS -H 'Host: churn.test' http://127.0.0.1:18080/metrics | grep '^http_requests_total'
```

## Delivery and evidence

- [CI](.github/workflows/ci.yml) tests service changes, builds and smoke-tests the image, scans with Trivy and publishes the full source SHA to GHCR. A serialized job advances the deployment tag. Manifest-only pushes skip the build. Argo CD auto-syncs and self-heals, leaving replicas to the [CPU HPA](deploy/hpa.yaml). [Training gate](.github/workflows/train-gate.yml) retains the starter MLflow checks.
- [Successful release](https://github.com/QotadaMaghairyh/AI381-Lab5-Kubernetes/actions/runs/50071899418) → [image update](https://github.com/QotadaMaghairyh/AI381-Lab5-Kubernetes/commit/c54af5b94177c150f5792bad6451767f788270d6) → [bad readiness path](https://github.com/QotadaMaghairyh/AI381-Lab5-Kubernetes/commit/a5eafe85a2204e6838a80f529d67eb66b2c861f5) → [Git revert](https://github.com/QotadaMaghairyh/AI381-Lab5-Kubernetes/commit/d703ba33b13fb971daee5b0d2564636cc3091821). The old replicas stayed ready during the failed rollout.
- [Private Grafana access](monitoring/README.md) and [k6 instructions](loadtest/README.md). The extended run scaled 2 → 3 → 6 before interruption during ramp-down. The separate confirmation completed 17,786 requests with 34 dropped iterations. The HPA eventually returned to two.
- [Prediction SLO and alert](monitoring/SLO.md). The 99% rolling 30-day target spans more than the lab's two-day retention. The short warning fired and recovered during a controlled drill.
- [Offline drift analysis](drift/README.md) and [Evidently HTML](drift/drift.html) cover synthetic inputs. Download the HTML to view it locally. [COST.md](COST.md) estimates monthly AKS costs using observed lab usage and pricing assumptions.
