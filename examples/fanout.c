void printf(const char*, ...);

void a(){ printf("a"); }
void b(){ printf("b"); }
void c(){ printf("c"); }
void d(){ printf("d"); }
void e(){ printf("e"); }
void dead(){}

void controller() {
    a();
    b();
    c();
    d();
    e();
}

int main() {
    controller();
    return 0;
}
