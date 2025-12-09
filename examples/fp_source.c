void printf(const char*, ...);

void hello() {
    printf("hello\n");
}

void world() {
    printf("world\n");
}

int main() {
    void (*fp)() = hello;
    fp();       // indirect call (binary mode catches it)
    fp = world;
    fp();       // another indirect call
    return 0;
}
