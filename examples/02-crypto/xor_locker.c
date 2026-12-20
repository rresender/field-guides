// xor_locker.c: toy file locker for teaching. Repeating-key XOR.
//
//   ./xor_locker <file>   writes <file>.locked
//
// The key is generated at build time by the Makefile, so you don't know it either.
// Exercise: recover it from the .locked file alone.
#include <stdio.h>
#include <string.h>

#ifndef KEY
#error "build with make: it generates a random KEY"
#endif

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "usage: %s <file>\n", argv[0]);
    return 2;
  }
  const char *key = KEY;
  size_t klen = strlen(key);

  FILE *in = fopen(argv[1], "rb");
  if (!in) { perror("open input"); return 1; }
  char outname[4096];
  snprintf(outname, sizeof outname, "%s.locked", argv[1]);
  FILE *out = fopen(outname, "wb");
  if (!out) { perror("open output"); return 1; }

  int c;
  size_t i = 0;
  while ((c = fgetc(in)) != EOF) fputc((unsigned char)c ^ (unsigned char)key[i++ % klen], out);

  fclose(in);
  fclose(out);
  return 0;
}
