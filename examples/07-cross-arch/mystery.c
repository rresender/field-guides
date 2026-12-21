// mystery.c: one small, freestanding function, compiled for two CPUs you may not have.
//
// Exercise (see README): without reimplementing this logic by hand, find what
// transform(0x1337) returns, using only the compiled objects.
//
// Don't read below this line before trying.
// ---------------------------------------------------------------------------

unsigned int transform(unsigned int x) {
  for (int i = 0; i < 13; i++) {
    x = (x << 5 | x >> 27) ^ 0x5bd1e995u;  // rotate left 5, then mix
    x += (unsigned int)((int)x >> 3);      // arithmetic shift: sign bits leak in
  }
  return x;
}
