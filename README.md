# Firmware Boot CI Demo

Build a Cortex-M3 firmware image, boot it in QEMU, and verify UART commands from Python. The `no_reply` build boots and receives `PING`, but intentionally sends no response. Jenkins must pass `ok` and fail `no_reply` in the UART test stage.

## Requirements

- Docker Engine with permission to build and run containers.
- GNU Make, Bash, and `tar` on the host or Jenkins agent.
- No host ARM toolchain or QEMU install is needed. Both run in the project Docker image.

The project uses the QEMU `lm3s6965evb` machine. Firmware starts from its own ELF, initializes UART0, then prints `READY`. The Python test sends `PING\n` and requires an exact `PONG\n` line.

## Tool versions

Observed in the project Docker image on 2026-12-10:

- GNU Arm Embedded GCC 12.2.1 20221205 (Debian package `15:12.2.rel1-1`)
- QEMU 7.2.22 (Debian package `1:7.2+dfsg-7+deb12u18+b3`)
- Python 3.11.2
- GNU Make 4.3

Both local and Jenkins commands build and run the same Docker image from `Dockerfile`.

## Run locally

From a clean checkout:

```sh
git clone <repository-url> firmware-boot-ci-demo
cd firmware-boot-ci-demo
make verify MODE=ok
```

This command returns 0. It builds an ELF and logs `RX READY`, `TX PING`, and `RX PONG`.

```sh
make verify MODE=no_reply
```

This command returns nonzero by design. It builds a separate ELF, logs `RX READY` and `TX PING`, then fails with `Timed out waiting for PONG`.

Each mode writes files under `build/<mode>/`:

- `firmware.elf` and `firmware.map`
- `uart.log` with monotonic timestamps and UART direction
- `qemu.stderr.log` with QEMU diagnostics
- `junit.xml` for both pass and failure

`make versions` prints the tool versions in the Docker image.

## Configure Jenkins

1. Make a bare clone available to the local Jenkins container:

   ```sh
   git clone --bare /path/to/firmware-boot-ci-demo /tmp/firmware-boot-ci-demo.git
   docker exec jenkins-master mkdir -p /var/jenkins_home/repos
   docker cp /tmp/firmware-boot-ci-demo.git jenkins-master:/var/jenkins_home/repos/
   docker exec -d jenkins-master git daemon --reuseaddr --base-path=/var/jenkins_home/repos --export-all --listen=127.0.0.1 --port=9418
   ```

   This exposes the read-only repository only inside the Jenkins container. It avoids direct local-path checkouts, which the Jenkins Git plugin blocks by default.
2. Create a Pipeline job from SCM. Set the Git URL to `git://localhost:9418/firmware-boot-ci-demo.git`, branch to `*/main`, and script path to `Jenkinsfile`.
3. Ensure the Jenkins agent has Docker CLI access to a Docker daemon. The local Jenkins lab container must mount `/var/run/docker.sock`.
4. Run with `MODE=ok` for SUCCESS. Run with `MODE=no_reply` to see FAILURE in `UART Test`.

After a new commit, refresh the bare clone and repeat the copy step. Restart the Git daemon after restarting Jenkins. The Git plugin blocks local file URLs by default; see its [local checkout security note](https://plugins.jenkins.io/git/).

The pipeline deletes the previous workspace before checkout. It builds the ELF, runs the UART test, archives ELF/map/log files, and publishes JUnit results even when the test fails. Docker build and test stages use the same project image and workspace.

## Read a failed run

For `MODE=no_reply`, open the `UART Test` console output. The UART log should end with `FAIL Timed out waiting for PONG`. Open the archived `junit.xml` to see one failed `ping_returns_pong` test. `qemu.stderr.log` contains QEMU diagnostics separately.

## Jenkins build evidence

Builds #3, #4, and #5 exercised both firmware modes and recovery after the timeout. See the [console excerpts and archived JUnit reports](evidence/README.md).
