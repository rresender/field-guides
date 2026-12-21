// native_ref.c: the ground truth, compiled for your own CPU.
// Used only to PROVE that the emulated results are right.
#include <stdio.h>
#include <stdlib.h>

unsigned int transform(unsigned int x);

int main(int argc, char **argv) {
  unsigned int x = argc > 1 ? (unsigned int)strtoul(argv[1], NULL, 0) : 0x1337;
  printf("native  transform(0x%x) = 0x%08x\n", x, transform(x));
  return 0;
}
