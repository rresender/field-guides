CC  ?= cc
# A fresh random key every time xor_locker is built. You never see it.
KEY := $(shell python3 -c "import secrets; print(secrets.token_hex(5))")

.PHONY: all lab clean

all: xor_locker seed_locker

xor_locker: xor_locker.c
	@$(CC) -O1 -DKEY='"$(KEY)"' $< -o $@
	@echo "built xor_locker (key hidden)"

seed_locker: seed_locker.c
	$(CC) -O1 $< -o $@

# Build, create victim files, lock them, delete the originals.
lab: clean all
	python3 make_samples.py
	./xor_locker samples/report.tar && rm samples/report.tar
	./seed_locker samples/invoice.pdf && rm samples/invoice.pdf
	@echo
	@echo "Recover samples/*.locked without reading the sources or the Makefile key."
	@echo "Check yourself against samples/expected.sha256."

clean:
	rm -rf xor_locker seed_locker samples *.dSYM
