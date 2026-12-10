# Jenkins acceptance runs

Job `firmware-boot` ran on an isolated Jenkins 2.580.3 controller. All three builds checked out `ddc3a204476190abc3f9e743d69fa1d361bc68db`. Each console excerpt and JUnit file below came from its numbered build.

## Build #3 · ok · SUCCESS

JUnit recorded 1 pass and 0 failure. [Archived XML](build-3-junit.xml)

ELF SHA-256: `243c2f97906cdf86911ea8b8cbc3b27af8d1f466569062caa888041f5d4703b1`

```text
[Pipeline] { (Build ELF)
[Pipeline] { (UART Test)
   0.019 RX READY
   0.019 TX PING
   0.019 RX PONG
Recording test results
Finished: SUCCESS
```

## Build #4 · no_reply · FAILURE

JUnit recorded 0 pass and 1 failure. [Archived XML](build-4-junit.xml)

ELF SHA-256: `128409cc98bb4d88f012a0085f6b96d504d6377a45f6b900c9d87977ff93ea9a`

```text
[Pipeline] { (Build ELF)
[Pipeline] { (UART Test)
   0.015 RX READY
   0.016 TX PING
   1.019 FAIL Timed out waiting for PONG
Recording test results
Finished: FAILURE
```

## Build #5 · ok · SUCCESS

JUnit recorded 1 pass and 0 failure. [Archived XML](build-5-junit.xml)

ELF SHA-256: `243c2f97906cdf86911ea8b8cbc3b27af8d1f466569062caa888041f5d4703b1`

```text
[Pipeline] { (Build ELF)
[Pipeline] { (UART Test)
   0.021 RX READY
   0.021 TX PING
   0.021 RX PONG
Recording test results
Finished: SUCCESS
```
