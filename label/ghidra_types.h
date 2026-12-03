#ifndef SI670_GHIDRA_TYPES_H
#define SI670_GHIDRA_TYPES_H
#include <stdint.h>
/* Ghidra's unknown-width scalar placeholders and p-code display helpers. */
typedef uint8_t undefined, undefined1, byte, uchar;
typedef uint16_t undefined2, word, ushort;
typedef uint32_t undefined3, undefined4, dword, uint;
typedef uint64_t undefined5, undefined6, undefined7, undefined8, qword, ulong, ulonglong;
typedef int64_t longlong;
typedef __uint128_t undefined16, uint16;
typedef unsigned char code;

#define SI670_CAT(h, l, a, b) \
    ((((__uint128_t)(a) & (((__uint128_t)1 << ((h)*8)) - 1)) << ((l)*8)) | \
      ((__uint128_t)(b) & (((__uint128_t)1 << ((l)*8)) - 1)))
#define CONCAT11(a, b) ((uint16_t)SI670_CAT(1, 1, a, b))
#define CONCAT12(a, b) ((uint32_t)SI670_CAT(1, 2, a, b))
#define CONCAT13(a, b) ((uint32_t)SI670_CAT(1, 3, a, b))
#define CONCAT14(a, b) ((uint64_t)SI670_CAT(1, 4, a, b))
#define CONCAT17(a, b) ((uint64_t)SI670_CAT(1, 7, a, b))
#define CONCAT21(a, b) ((uint32_t)SI670_CAT(2, 1, a, b))
#define CONCAT22(a, b) ((uint32_t)SI670_CAT(2, 2, a, b))
#define CONCAT31(a, b) ((uint32_t)SI670_CAT(3, 1, a, b))
#define CONCAT44(a, b) ((uint64_t)SI670_CAT(4, 4, a, b))
#define CONCAT71(a, b) ((uint64_t)SI670_CAT(7, 1, a, b))
#define CONCAT88(a, b) ((__uint128_t)SI670_CAT(8, 8, a, b))

#define SI670_SUB(t, a, b) ((t)((__uint128_t)(a) >> (8 * (b))))
#define SUB21(a,b) SI670_SUB(uint8_t, a, b)
#define SUB41(a,b) SI670_SUB(uint8_t, a, b)
#define SUB42(a,b) SI670_SUB(uint16_t, a, b)
#define SUB81(a,b) SI670_SUB(uint8_t, a, b)
#define SUB82(a,b) SI670_SUB(uint16_t, a, b)
#define SUB84(a,b) SI670_SUB(uint32_t, a, b)
#define SUB161(a,b) SI670_SUB(uint8_t, a, b)
#define SUB162(a,b) SI670_SUB(uint16_t, a, b)
#define SUB164(a,b) SI670_SUB(uint32_t, a, b)
#define SUB168(a,b) SI670_SUB(uint64_t, a, b)
#endif
