#ifndef SI670_RUNNER_H
#define SI670_RUNNER_H
#include <stddef.h>
void __si_out(const char *text);
void __si_string(const char *value, size_t bound);
void __si_float(double value);
#endif
