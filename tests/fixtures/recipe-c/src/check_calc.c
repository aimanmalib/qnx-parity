/* Prints TAP. The "divide" test fails when FAKE_QNX is set, standing in for a QNX-only failure. */
#include <stdio.h>
#include <stdlib.h>

int calc_add(int a, int b);
int calc_sub(int a, int b);

int main(void)
{
    printf("TAP version 13\n1..3\n");
    printf("%s 1 - add\n", calc_add(2, 3) == 5 ? "ok" : "not ok");
    printf("%s 2 - sub\n", calc_sub(2, 3) == -1 ? "ok" : "not ok");
    printf("%s 3 - divide\n", getenv("FAKE_QNX") ? "not ok" : "ok");
    return 0;
}
