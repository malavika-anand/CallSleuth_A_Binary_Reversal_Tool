#include <stdio.h>
#include <stdlib.h>

int square(int x) {
    return x * x;
}

int compute(int (*fp)(int), int n) {
    return fp(n);  // indirect call (binary mode)
}

int main() {
    printf("Test\n");     // PLT call
    int *arr = malloc(sizeof(int)*3);   // PLT call
    int result = compute(square, 5);    // indirect
    free(arr);                          // PLT call
    return result;
}
