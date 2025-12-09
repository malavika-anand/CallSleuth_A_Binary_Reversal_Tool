void printf(const char*, ...);

void A();
void B();
void C();
void dispatcher();

void A() {
    printf("A\n");
    B();
}

void B() {
    printf("B\n");
    C();
}

void C() {
    printf("C\n");
    A();  // cycle
}

void dispatcher() {
    A();
    B();
    C();
}

int main() {
    dispatcher();
    return 0;
}
