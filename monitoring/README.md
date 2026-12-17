# AI381 observability on Minikube

Run from the repository root with Helm and kubectl. The existing churn-api
Service must have label `app: churn-api` in `default` and port name `http`.
Helm owns the stack, ServiceMonitor, Prometheus datasource and dashboard
ConfigMap. Argo CD continues to own the application resources in `deploy/`.
After editing the values or dashboard, repeat this command. No CI build is needed.
See [prediction availability](SLO.md) for the Helm-managed alert and
[load testing](../loadtest/README.md) for the private k6 scenarios.

```bash
helm upgrade --install monitoring kube-prometheus-stack \
  --repo https://prometheus-community.github.io/helm-charts --version 96.5.0 \
  --kube-context minikube -n monitoring --create-namespace \
  -f monitoring/values.yaml \
  --set-file 'extraManifests.churn.data.churn-api\.json=monitoring/churn-api.json' \
  --wait --timeout 8m --hide-notes
```

The chart generates a Grafana admin password in the monitoring-grafana Secret.
Keep it out of Git and screenshots. Prometheus retains two days of data on
ephemeral storage. The dashboard JSON uses the provisioned datasource UID
`prometheus`. Use the same UID if importing into another Grafana instance.

## Private Grafana access in Codespaces

In the Codespaces **Ports** tab forward port **3000**, set **Port Visibility**
to **Private**, then start this command and leave it running.

```bash
kubectl --context minikube -n monitoring port-forward --address 127.0.0.1 svc/monitoring-grafana 3000:80
```

Confirm the port is private before choosing **Open in Browser**. Sign in as
`admin`. In a second private terminal, retrieve the password only when needed.
The following command displays it locally. Avoid recording or sharing it.

```bash
kubectl --context minikube -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 --decode
echo
```

Search Dashboards for **AI381 · Churn API** or append
`/d/ai381-churn/ai381-c2b7-churn-api` to the forwarded URL. Stop the
port-forward with Ctrl+C and remove the port in Codespaces when finished.

## Reading the panels

- Request rate, p95 and HTTP errors use two-minute windows across replicas.
  Health probes and scrapes are excluded. HTTP errors include validation
  failures (4xx) and server errors (5xx). Without requests there is no
  percentile or error denominator. With traffic but no errors the ratio is zero.
- The distribution shows estimated counts over the last five minutes.
  Each non-overlapping interval excludes its lower bound except the first,
  which includes zero. Adjacent cumulative bucket increases are subtracted.
  The final finite bound includes 1, so +Inf would duplicate observations.
  Prometheus extrapolation can produce fractional counts.
- With sparse traffic, zoom the dashboard to a window containing requests.
  New status counters need two scrapes for rate calculations. Scrapes run
  every 15 seconds. Check per-pod health in Grafana Explore with
  `up{namespace="default",service="churn-api"}`, expecting a 1 per replica.
