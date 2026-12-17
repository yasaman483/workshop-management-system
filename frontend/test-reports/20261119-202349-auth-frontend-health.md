# auth-frontend-health

Inspect the running frontend container and its healthcheck after API integration.

- Time (Asia/Tehran): 2026-11-19T20:23:49.925002+03:30
- Command: `docker compose ps --format json`
- Result: PASS
- Exit code: 0

```text
{"Command":"\"docker-entrypoint.s…\"","CreatedAt":"2026-11-19 20:18:25 +0330 +0330","Engine":"","ExitCode":0,"Health":"healthy","ID":"72ac8caf4503","Image":"frontend-frontend","Labels":"com.docker.compose.depends_on=,com.docker.compose.oneoff=False,com.docker.compose.project=frontend,com.docker.compose.project.working_dir=D:\\uni\\Software Engineering\\FrontEnd,com.docker.compose.replace=frontend-1,com.docker.compose.service=frontend,com.docker.compose.version=5.6.0,com.docker.compose.config-hash=f17a7e4bbd3aea38f2dee8ca84228d320679dfd8e6e3c3776685dc877ef0c364,com.docker.compose.container-number=1,com.docker.compose.image=sha256:96d35897bf569392dd65bafc1c839eb8e993aec8265e2fab37df9ab9781c197f,com.docker.compose.project.config_files=D:\\uni\\Software Engineering\\FrontEnd\\compose.yaml,desktop.docker.io/ports.scheme=v2,desktop.docker.io/ports/8080/tcp=:8080","LocalVolumes":"0","Mounts":"","Name":"frontend-frontend-1","Names":"frontend-frontend-1","Networks":"frontend_default","Ports":"0.0.0.0:8080-\u003e8080/tcp, [::]:8080-\u003e8080/tcp","Project":"frontend","Publishers":[{"URL":"0.0.0.0","TargetPort":8080,"PublishedPort":8080,"Protocol":"tcp"},{"URL":"::","TargetPort":8080,"PublishedPort":8080,"Protocol":"tcp"}],"RunningFor":"5 minutes ago","Service":"frontend","Size":"0B","State":"running","Status":"Up 5 minutes (healthy)"}

```
