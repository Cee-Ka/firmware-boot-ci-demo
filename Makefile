MODE ?= ok
TOOLCHAIN_IMAGE ?= firmware-boot-ci-toolchain
BUILD_DIR := build/$(MODE)
MODE_DEFINE := $(if $(filter no_reply,$(MODE)),-DNO_REPLY,)

ifeq ($(filter $(MODE),ok no_reply),)
$(error MODE must be ok or no_reply)
endif

.PHONY: image build test verify versions build-local test-local verify-local

image:
	docker build --tag $(TOOLCHAIN_IMAGE) --file Dockerfile .

build: image
	./scripts/run-in-toolchain.sh $(TOOLCHAIN_IMAGE) make build-local MODE=$(MODE)

test: image
	./scripts/run-in-toolchain.sh $(TOOLCHAIN_IMAGE) make test-local MODE=$(MODE)

verify: image
	./scripts/run-in-toolchain.sh $(TOOLCHAIN_IMAGE) make verify-local MODE=$(MODE)

versions: image
	./scripts/run-in-toolchain.sh $(TOOLCHAIN_IMAGE) sh -c 'arm-none-eabi-gcc --version | head -n 1; qemu-system-arm --version | head -n 1; python3 --version; make --version | head -n 1'

build-local: $(BUILD_DIR)/firmware.elf

$(BUILD_DIR)/firmware.elf: src/main.c linker.ld
	mkdir -p $(BUILD_DIR)
	arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -ffreestanding -fdata-sections -ffunction-sections -Wall -Wextra -Werror -O2 $(MODE_DEFINE) -nostdlib -Wl,--gc-sections -Wl,-Map,$(BUILD_DIR)/firmware.map -T linker.ld -o $@ src/main.c

test-local: build-local
	python3 scripts/test_uart.py --elf $(BUILD_DIR)/firmware.elf --mode $(MODE) --junit $(BUILD_DIR)/junit.xml --uart-log $(BUILD_DIR)/uart.log --qemu-stderr $(BUILD_DIR)/qemu.stderr.log

verify-local: build-local
	python3 scripts/test_uart.py --elf $(BUILD_DIR)/firmware.elf --mode $(MODE) --junit $(BUILD_DIR)/junit.xml --uart-log $(BUILD_DIR)/uart.log --qemu-stderr $(BUILD_DIR)/qemu.stderr.log
