/* Demonstrate compiler reassociation on a fixed cancellation example. */
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char *argv[])
{
    if (argc != 4 || FLT_RADIX != 2 || DBL_MANT_DIG != 53) {
        fputs("expected three known finite inputs and binary64 double\n", stderr);
        return EXIT_FAILURE;
    }

    double total = 0.0;
    double correction = 0.0;
    for (int i = 1; i < argc; ++i) {
        char *end = NULL;
        double value = strtod(argv[i], &end);
        if (end == argv[i] || *end != '\0') {
            fputs("expected a numeric operand\n", stderr);
            return EXIT_FAILURE;
        }

        double updated = total + value;
        if (fabs(total) >= fabs(value)) {
            correction += (total - updated) + value;
        } else {
            correction += (value - updated) + total;
        }
        total = updated;
    }

    printf("total=%a correction=%a result=%a\n", total, correction, total + correction);
    return EXIT_SUCCESS;
}
