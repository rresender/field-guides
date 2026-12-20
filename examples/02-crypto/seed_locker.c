// seed_locker.c: toy file locker for teaching. Keystream from libc rand(),
// seeded with the current time. Nothing about the key is stored anywhere.
//
//   ./seed_locker <file>   writes <file>.locked
//
// Exercise: recover the file anyway.
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "usage: %s <file>\n", argv[0]);
    return 2;
  }
  srand((unsigned)time(NULL));

  FILE *in = fopen(argv[1], "rb");
  if (!in) { perror("open input"); return 1; }
  char outname[4096];
  snprintf(outname, sizeof outname, "%s.locked", argv[1]);
  FILE *out = fopen(outname, "wb");
  if (!out) { perror("open output"); return 1; }

  int c;
  while ((c = fgetc(in)) != EOF) fputc((unsigned char)c ^ ((rand() >> 8) & 0xff), out);

  fclose(in);
  fclose(out);
  return 0;
}
