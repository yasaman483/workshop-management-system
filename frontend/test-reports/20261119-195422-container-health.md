# container-health

Verify the frontend container is running and has passed its configured healthcheck.

- Time (Asia/Tehran): 2026-11-19T19:54:22.463471+03:30
- Command: `docker compose ps --format json`
- Result: PASS
- Exit code: 0

```text
{"Command":"\"docker-entrypoint.s…\"","CreatedAt":"2026-11-19 19:53:31 +0330 +0330","Engine":"","ExitCode":0,"Health":"healthy","ID":"6bd2d44c4d18","Image":"frontend-frontend","Labels":"com.docker.compose.container-number=1,com.docker.compose.depends_on=,com.docker.compose.oneoff=False,com.docker.compose.project.config_files=D:\\uni\\Software Engineering\\FrontEnd\\compose.yaml,com.docker.compose.service=frontend,com.docker.compose.version=5.6.0,desktop.docker.io/ports.scheme=v2,com.docker.compose.config-hash=ef62f2858cc025f748acb3db110ea7983766a5d1c8c951e1acd68b64d6e30906,com.docker.compose.image=sha256:0487b753cc35e7769f545109f8a87c506be3ed8e140644667e6bc0a604da2364,com.docker.compose.project=frontend,com.docker.compose.project.working_dir=D:\\uni\\Software Engineering\\FrontEnd,com.docker.compose.replace=frontend-1,desktop.docker.io/ports/8080/tcp=:8080","LocalVolumes":"0","Mounts":"","Name":"frontend-frontend-1","Names":"frontend-frontend-1","Networks":"frontend_default","Ports":"0.0.0.0:8080-\u003e8080/tcp, [::]:8080-\u003e8080/tcp","Project":"frontend","Publishers":[{"URL":"0.0.0.0","TargetPort":8080,"PublishedPort":8080,"Protocol":"tcp"},{"URL":"::","TargetPort":8080,"PublishedPort":8080,"Protocol":"tcp"}],"RunningFor":"51 seconds ago","Service":"frontend","Size":"0B","State":"running","Status":"Up 50 seconds (healthy)"}

```
