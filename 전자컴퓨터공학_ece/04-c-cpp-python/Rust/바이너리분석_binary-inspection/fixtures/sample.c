/* Native ELF fixture: initialized and zero-fill data, with an executable entry. */
static volatile unsigned data = 0x12345678u;
static volatile unsigned zeroed[128];
int main(void) {
    zeroed[0] = data;
    return zeroed[0] != data;
}
