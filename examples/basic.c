void printf(const char*, ...);   // safe stub

void foo();
void bar();
void baz();
void dead_func();

void foo() {
    printf("foo\n");
    bar();
}

void bar() {
    printf("bar\n");
}

void baz() {
    printf("baz\n");
    foo();
    bar();
}

int main() {
    baz();
    return 0;
}

void dead_func() {
    printf("I am dead\n");
}
