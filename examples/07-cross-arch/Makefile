# Cross-compile one function to x86-64 and AArch64 ELF objects, from any host.
# No linker needed: relocatable objects are enough to read and to emulate.
#
# macOS: Homebrew LLVM (Apple clang cannot emit ELF)
#   make LLVM=/opt/homebrew/opt/llvm/bin/
# Linux: plain `make` (needs clang and llvm)

LLVM ?=
CC   := $(LLVM)clang
CFLAGS := -O1 -ffreestanding -fno-stack-protector -fno-pic -c

.PHONY: all disasm ref clean

all: mystery_x86_64.o mystery_aarch64.o

mystery_x86_64.o: mystery.c
	$(CC) --target=x86_64-linux-gnu $(CFLAGS) $< -o $@

mystery_aarch64.o: mystery.c
	$(CC) --target=aarch64-linux-gnu $(CFLAGS) $< -o $@

# llvm-objdump reads every architecture LLVM supports, whatever the host is
disasm: all
	$(LLVM)llvm-objdump -d --no-show-raw-insn -M intel mystery_x86_64.o
	$(LLVM)llvm-objdump -d --no-show-raw-insn mystery_aarch64.o

# ground truth on the host CPU (proof step only)
ref: mystery.c native_ref.c
	$(CC) -O1 mystery.c native_ref.c -o native_ref
	./native_ref 0x1337

clean:
	rm -f *.o native_ref
