# initial-docker-build

Build the initial React application and start the Nginx service through Docker Compose.

- Time (Asia/Tehran): 2026-11-19T19:42:51.005403+03:30
- Command: `docker compose up --build -d`
- Result: FAIL
- Exit code: 1

```text
 Image frontend-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 541B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 468B 0.0s done
#2 DONE 0.1s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.1s

#4 [internal] load metadata for docker.io/library/nginx:alpine
#4 ERROR: failed to authorize: failed to fetch anonymous token: unexpected status from GET request to https://auth.docker.io/token?scope=repository%3Alibrary%2Fnginx%3Apull&service=registry.docker.io: 403 Forbidden
------
 > [internal] load metadata for docker.io/library/nginx:alpine:
------
Dockerfile:10

--------------------

   8 |     RUN npm run build

   9 |

  10 | >>> FROM nginx:alpine

  11 |     COPY nginx.conf /etc/nginx/conf.d/default.conf

  12 |     COPY --from=build /app/dist /usr/share/nginx/html

--------------------

failed to solve: failed to fetch anonymous token: unexpected status from GET request to https://auth.docker.io/token?scope=repository%3Alibrary%2Fnginx%3Apull&service=registry.docker.io: 403 Forbidden

119  /usr/local/bin/dockerd --config-file /run/config/docker/daemon.json

google.golang.org/grpc.(*ClientConn).Invoke

	/root/build-deb/engine/vendor/google.golang.org/grpc/call.go:35

github.com/moby/buildkit/session/auth.(*authClient).FetchToken

	/root/build-deb/engine/vendor/github.com/moby/buildkit/session/auth/auth_grpc.pb.go:59

github.com/moby/buildkit/session/auth.FetchToken.func1

	/root/build-deb/engine/vendor/github.com/moby/buildkit/session/auth/auth.go:66

github.com/moby/buildkit/session.(*Manager).Any

	/root/build-deb/engine/vendor/github.com/moby/buildkit/session/group.go:87

github.com/moby/buildkit/session/auth.FetchToken

	/root/build-deb/engine/vendor/github.com/moby/buildkit/session/auth/auth.go:63

github.com/moby/buildkit/util/resolver.(*authFetcher).fetchToken

	/root/build-deb/engine/vendor/github.com/moby/buildkit/util/resolver/authorizer.go:352

github.com/moby/buildkit/util/resolver.(*authFetcher).doBearerAuth.func1

	/root/build-deb/engine/vendor/github.com/moby/buildkit/util/resolver/authorizer.go:318

github.com/moby/buildkit/util/flightcontrol.(*call[...]).run

	/root/build-deb/engine/vendor/github.com/moby/buildkit/util/flightcontrol/flightcontrol.go:122

sync.(*Once).doSlow

	/usr/local/go/src/sync/once.go:78

sync.(*Once).Do

	/usr/local/go/src/sync/once.go:69

runtime.goexit

	/usr/local/go/src/runtime/asm_amd64.s:1771



1632 v0.37.2 C:\Users\Lenovo\.docker\cli-plugins\docker-buildx.exe bake --file - --progress rawjson --metadata-file C:\Users\Lenovo\AppData\Local\Temp\compose-build-metadataFile-3b6003a7-7d2e-4526-8ee3-03ba0b518f14.json --allow fs.read=D:\uni\Software Engineering\FrontEnd

google.golang.org/grpc.(*ClientConn).Invoke

	google.golang.org/grpc@v1.83.2/call.go:35

github.com/moby/buildkit/frontend/gateway/pb.(*lLBBridgeClient).Solve

	github.com/moby/buildkit@v0.33.1/frontend/gateway/pb/gateway_grpc.pb.go:105

github.com/moby/buildkit/client.(*gatewayClientForBuild).Solve

	github.com/moby/buildkit@v0.33.1/client/build.go:98

github.com/moby/buildkit/frontend/gateway/grpcclient.(*grpcClient).Solve

	github.com/moby/buildkit@v0.33.1/frontend/gateway/grpcclient/client.go:416

github.com/docker/buildx/build.solve

	github.com/docker/buildx/build/build.go:1402

github.com/docker/buildx/build.BuildWithResultHandler.func2.4.2

	github.com/docker/buildx/build/build.go:704

github.com/moby/buildkit/frontend/gateway/grpcclient.(*grpcClient).Run

	github.com/moby/buildkit@v0.33.1/frontend/gateway/grpcclient/client.go:219

github.com/moby/buildkit/client.(*Client).Build.func2

	github.com/moby/buildkit@v0.33.1/client/build.go:59

github.com/moby/buildkit/client.(*Client).solve.func3

	github.com/moby/buildkit@v0.33.1/client/solve.go:351

golang.org/x/sync/errgroup.(*Group).Go.func1

	golang.org/x/sync@v0.22.0/errgroup/errgroup.go:93

runtime.goexit

	runtime/asm_amd64.s:1771



119  /usr/local/bin/dockerd --config-file /run/config/docker/daemon.json

github.com/moby/buildkit/frontend/gateway.(*llbBridgeForwarder).Return

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/gateway/gateway.go:1079

github.com/moby/buildkit/control/gateway.(*GatewayForwarder).Return

	/root/build-deb/engine/vendor/github.com/moby/buildkit/control/gateway/gateway.go:109

github.com/moby/buildkit/frontend/gateway/pb._LLBBridge_Return_Handler.func1

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/gateway/pb/gateway_grpc.pb.go:523

google.golang.org/grpc.getChainUnaryHandler.func1

	/root/build-deb/engine/vendor/google.golang.org/grpc/server.go:1256

github.com/moby/moby/v2/daemon/server/router/grpc.unaryInterceptor

	/root/build-deb/engine/daemon/server/router/grpc/grpc.go:77

google.golang.org/grpc.NewServer.chainUnaryServerInterceptors.chainUnaryInterceptors.func1

	/root/build-deb/engine/vendor/google.golang.org/grpc/server.go:1247

github.com/moby/buildkit/frontend/gateway/pb._LLBBridge_Return_Handler

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/gateway/pb/gateway_grpc.pb.go:525

google.golang.org/grpc.(*Server).processUnaryRPC

	/root/build-deb/engine/vendor/google.golang.org/grpc/server.go:1443

google.golang.org/grpc.(*Server).handleStream

	/root/build-deb/engine/vendor/google.golang.org/grpc/server.go:1858

google.golang.org/grpc.(*Server).serveStreams.func2.1

	/root/build-deb/engine/vendor/google.golang.org/grpc/server.go:1078

runtime.goexit

	/usr/local/go/src/runtime/asm_amd64.s:1771



1632 v0.37.2 C:\Users\Lenovo\.docker\cli-plugins\docker-buildx.exe bake --file - --progress rawjson --metadata-file C:\Users\Lenovo\AppData\Local\Temp\compose-build-metadataFile-3b6003a7-7d2e-4526-8ee3-03ba0b518f14.json --allow fs.read=D:\uni\Software Engineering\FrontEnd

github.com/moby/buildkit/session/auth/authprovider.(*authProvider).FetchToken

	github.com/moby/buildkit@v0.33.1/session/auth/authprovider/authprovider.go:163

github.com/moby/buildkit/session/auth._Auth_FetchToken_Handler.func1

	github.com/moby/buildkit@v0.33.1/session/auth/auth_grpc.pb.go:166

github.com/moby/buildkit/session/auth._Auth_FetchToken_Handler

	github.com/moby/buildkit@v0.33.1/session/auth/auth_grpc.pb.go:168

google.golang.org/grpc.(*Server).processUnaryRPC

	google.golang.org/grpc@v1.83.2/server.go:1443

google.golang.org/grpc.(*Server).handleStream

	google.golang.org/grpc@v1.83.2/server.go:1858

google.golang.org/grpc.(*Server).serveStreams.func2.1

	google.golang.org/grpc@v1.83.2/server.go:1078

runtime.goexit

	runtime/asm_amd64.s:1771



119  /usr/local/bin/dockerd --config-file /run/config/docker/daemon.json

github.com/moby/buildkit/client/llb/sourceresolver.(*imageMetaResolver).ResolveImageConfig

	/root/build-deb/engine/vendor/github.com/moby/buildkit/client/llb/sourceresolver/imageresolver.go:51

github.com/moby/buildkit/frontend/gateway/forwarder.(*BridgeClient).ResolveImageConfig

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/gateway/forwarder/forward.go:111

github.com/moby/buildkit/frontend/dockerfile/builder.(*withResolveCache).ResolveImageConfig.func1

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/dockerfile/builder/resolvecache.go:37

github.com/moby/buildkit/util/flightcontrol.(*CachedGroup[...]).Do.func1

	/root/build-deb/engine/vendor/github.com/moby/buildkit/util/flightcontrol/cached.go:43

github.com/moby/buildkit/util/flightcontrol.(*call[...]).run

	/root/build-deb/engine/vendor/github.com/moby/buildkit/util/flightcontrol/flightcontrol.go:122



1632 v0.37.2 C:\Users\Lenovo\.docker\cli-plugins\docker-buildx.exe bake --file - --progress rawjson --metadata-file C:\Users\Lenovo\AppData\Local\Temp\compose-build-metadataFile-3b6003a7-7d2e-4526-8ee3-03ba0b518f14.json --allow fs.read=D:\uni\Software Engineering\FrontEnd

google.golang.org/grpc.(*ClientConn).Invoke

	google.golang.org/grpc@v1.83.2/call.go:35

github.com/moby/buildkit/api/services/control.(*controlClient).Solve

	github.com/moby/buildkit@v0.33.1/api/services/control/control_grpc.pb.go:88

github.com/moby/buildkit/client.(*Client).solve.func2

	github.com/moby/buildkit@v0.33.1/client/solve.go:339

golang.org/x/sync/errgroup.(*Group).Go.func1

	golang.org/x/sync@v0.22.0/errgroup/errgroup.go:93



119  /usr/local/bin/dockerd --config-file /run/config/docker/daemon.json

github.com/moby/buildkit/frontend/dockerfile/dockerfile2llb.(*dispatchContext).resolveBaseImage

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/dockerfile/dockerfile2llb/convert.go:704

github.com/moby/buildkit/frontend/dockerfile/dockerfile2llb.(*dispatchContext).resolveReachableStages.func1

	/root/build-deb/engine/vendor/github.com/moby/buildkit/frontend/dockerfile/dockerfile2llb/convert.go:608

golang.org/x/sync/errgroup.(*Group).Go.func1

	/root/build-deb/engine/vendor/golang.org/x/sync/errgroup/errgroup.go:93

runtime.goexit

	/usr/local/go/src/runtime/asm_amd64.s:1771



1632 v0.37.2 C:\Users\Lenovo\.docker\cli-plugins\docker-buildx.exe bake --file - --progress rawjson --metadata-file C:\Users\Lenovo\AppData\Local\Temp\compose-build-metadataFile-3b6003a7-7d2e-4526-8ee3-03ba0b518f14.json --allow fs.read=D:\uni\Software Engineering\FrontEnd

github.com/moby/buildkit/client.(*Client).solve.func2

	github.com/moby/buildkit@v0.33.1/client/solve.go:341

golang.org/x/sync/errgroup.(*Group).Go.func1

	golang.org/x/sync@v0.22.0/errgroup/errgroup.go:93




```
