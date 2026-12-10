# Tiny suite for qnx-parity's own tests: builds one C program that prints TAP.
CC ?= cc

check_calc: calc.c check_calc.c
	$(CC) -o $@ calc.c check_calc.c

check: check_calc
	./check_calc > results.tap

.PHONY: check
