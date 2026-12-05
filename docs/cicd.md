# CI/CD y operación en producción

Principio: **el repositorio es producción**. Lo que está en `helm/products-cqrs` con `values-prod.yaml` es exactamente lo que corre en el servidor. Si se cambia algo a mano en el cluster, hay que llevar ese cambio al repo.

## Cómo funciona

| Workflow | Cuándo corre | Qué hace |
|---|---|---|
| `ci.yml` | En cada pull request y push a `main` | `dotnet restore` y `build`, `helm lint` (dev y prod), comprueba que dev y prod renderizan lo mismo (solo cambia el host del Ingress), que la versión coincide en todos los archivos y que la carpeta `k8s/` coincide con el chart, y construye la imagen sin publicarla |
| `cd.yml` | Al subir un tag `vX.Y.Z` (o manualmente con la versión) | Publica la imagen multiarquitectura en Docker Hub (si esa versión no existe) y despliega en producción con `helm upgrade --atomic`, sin ningún `--set`. Después verifica la imagen en ejecución y el sitio público |

El deploy corre en un runner self-hosted instalado en el servidor (solo conexiones salientes, no hace falta abrir puertos). Solo el job `deploy` lo usa, y solo con tags o ejecución manual: **nunca con pull requests**.

## Publicar una versión

1. Subir la versión en los tres lugares: `helm/products-cqrs/Chart.yaml` (`appVersion`), `helm/products-cqrs/values.yaml` (`api.image.tag`) y `docker-compose.yaml` (imagen de `api`).
2. Regenerar los manifiestos planos: `python3 scripts/generar-k8s.py` (la carpeta `k8s/` es el chart renderizado; el CI falla si no está al día).
3. Comprobarlo: `python3 scripts/verificar-consistencia.py --version X.Y.Z`
4. Commit y push a `main`. Esperar el CI en verde.
5. Crear el tag y subirlo:
   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```
6. En GitHub → Actions → CD: aprobar el despliegue (Environment `production`) y esperar el resumen.

Volver atrás: en el servidor, `helm rollback products-cqrs` (con `--atomic`, un deploy fallido ya se revierte solo).

## Configuración única en GitHub

- **Settings → Environments → New environment** `production`: agregar a tu usuario como *Required reviewers* y en *Deployment branches and tags* permitir solo el patrón de tag `v*`.
- **Settings → Secrets and variables → Actions**:
  - Secret `DOCKERHUB_TOKEN`: un token de acceso de Docker Hub con permiso de lectura y escritura (Account settings → Personal access tokens). No se usa la contraseña.
  - Variable `DOCKERHUB_USERNAME`: `fabriziogiovannifatechavera`.
- **Settings → Actions → General**: en *Fork pull request workflows* elegir *Require approval for all outside collaborators* y dejar los permisos del workflow en solo lectura.

## Runner en el servidor

Con el mismo usuario que corre minikube (para que herede `~/.kube` y `~/.minikube`), sin root:

1. En GitHub → **Settings → Actions → Runners → New self-hosted runner**, elegir Linux y la arquitectura del servidor (`uname -m`: `x86_64` es x64, `aarch64` es ARM64). GitHub muestra los comandos de descarga y un token temporal.
2. Ejecutar esos comandos y configurar con la etiqueta de producción:
   ```bash
   ./config.sh --url https://github.com/fabrizio-fatecha/clt-bootcamp --token <TOKEN> --labels products-prod
   sudo ./svc.sh install "$USER"
   sudo ./svc.sh start
   ```
3. Comprobar que ese usuario tiene `kubectl` en el PATH y que `kubectl get nodes` funciona. Helm lo instala el propio workflow.

Si el servidor se reinicia hay que volver a levantar el cluster con `minikube start`; mientras tanto el deploy falla con un mensaje que lo indica.

## Secret de producción (fuera del repo)

El Secret `products-cqrs-secret` se crea a mano y el chart lo referencia (`secret.existingSecret`). Claves:

| Clave | Obligatoria | Para qué |
|---|---|---|
| `POSTGRES_PASSWORD` | sí | Clave de la base de datos |
| `SEQ_FIRSTRUN_ADMINPASSWORDHASH` | sí | Hash de la clave del usuario `admin` de Seq (se aplica solo la primera vez que Seq arranca con el volumen vacío) |
| `SEQ_API_KEY` | no | API key de ingesta de Seq, si se activa |

Agregar la clave de Seq a un Secret que ya existe (sin dejar la contraseña en el historial de la terminal):

```bash
read -rs -p "Clave de admin de Seq: " SEQ_PASS; echo
HASH="$(printf '%s' "$SEQ_PASS" | docker run --rm -i datalust/seq:2026.2.17775 config hash)"
kubectl patch secret products-cqrs-secret -p "{\"stringData\":{\"SEQ_FIRSTRUN_ADMINPASSWORDHASH\":\"$HASH\"}}"
unset SEQ_PASS HASH
```

Si falta la clave, el primer deploy falla y `--atomic` lo revierte: producción queda como estaba.

## Ver los logs en Seq

Seq no está expuesto a internet. Se entra con port-forward, usuario `admin`:

```bash
kubectl port-forward svc/products-cqrs-seq 8081:80
```

y se abre http://localhost:8081. En *Settings → Retention* conviene definir una política (por ejemplo 7 días), porque el volumen es de 2 GiB.

Consultas útiles en el cuadro de búsqueda de Seq: `@Level = 'Warning'`, `@Level = 'Error'`, `StatusCode >= 400`, `ClientIp = '1.2.3.4'`.

## Si algo cambió a mano en el servidor

El paso «Diferencias entre el repo y producción» del deploy muestra en el log cualquier diferencia antes de aplicar. Para verlo a mano:

```bash
helm template products-cqrs helm/products-cqrs -f helm/products-cqrs/values-prod.yaml | kubectl diff -f -
```

La solución nunca es dejar la diferencia en el servidor: se lleva al repo (o se descarta) y se vuelve a desplegar.
