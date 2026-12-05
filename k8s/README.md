# Manifiestos de Kubernetes

Estos manifiestos son la **misma configuración que el chart de `helm/products-cqrs`** con `values-prod.yaml` (la de producción). No son una configuración distinta: si se cambia una cosa, hay que cambiarla en los dos lugares.

| Archivo | Qué es |
|---|---|
| `configmap.yaml` | Configuración de la API (puerto, base de datos, límites por IP, Seq) |
| `deployment.yaml` | La API: probes, recursos y `securityContext` (sin root, filesystem de solo lectura) |
| `service.yaml` | Service de la API |
| `ingress.yaml` | Ingress (host de producción) |
| `db-statefulset.yaml`, `db-service.yaml`, `db-initdb-configmap.yaml` | PostgreSQL con su volumen y los scripts SQL iniciales |
| `seq-service.yaml`, `seq-statefulset.yaml` | Seq, para los logs estructurados de Serilog |
| `secret.yaml.example` | Ejemplo del Secret (no se aplica solo; ver abajo) |

## Aplicar con kubectl

```bash
minikube start
kubectl create secret generic products-cqrs-secret \
  --from-literal=POSTGRES_PASSWORD='cambiar-esta-clave' \
  --from-literal=SEQ_FIRSTRUN_ADMINPASSWORDHASH='<hash de la clave de Seq>'
kubectl apply -f k8s/
kubectl rollout status deployment/products-cqrs-api
kubectl port-forward svc/products-cqrs-api 8080:80
```

La documentación queda en http://localhost:8080/scalar. El Secret real no va en el repo; `secret.yaml.example` solo muestra su forma y no lo aplica `kubectl apply -f k8s/` porque no termina en `.yaml`.

Los logs se ven en Seq (usuario `admin`): `kubectl port-forward svc/products-cqrs-seq 8081:80` y http://localhost:8081.

## Kubectl o Helm: uno por cluster

Se despliega con una de las dos herramientas, no con las dos sobre el mismo cluster: Helm no adopta recursos creados con `kubectl apply`. Producción usa Helm (`helm upgrade` desde el CD). Esta carpeta existe para leer la infraestructura completa de un vistazo y para desplegar sin Helm si hiciera falta.
