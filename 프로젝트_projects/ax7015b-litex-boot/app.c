/* Freestanding RV32IM, entered by the LiteX BIOS. No CPU-specific host includes. */
typedef unsigned u32;
#define MM(a) (*(volatile u32 *)(a))
static void emit(u32 c) {
    while (MM(UART_TXFULL)) { }
    MM(UART_RXTX)=c;
}
static void word(u32 d) {
    for(unsigned shift=32;shift;shift-=4) {
        unsigned n=d>>(shift-4)&15;
        emit(n<10 ? n+'0' : n-10+'a');
    }
    emit(' ');
}
static void text(const char *s) {while(*s)emit(*s++);}
static u32 now(void) {
    MM(TIMER0_UPDATE_VALUE)=1;
    return MM(TIMER0_VALUE);
}
void run(u32 seed) {
    volatile u32 *ram=(volatile u32 *)0x40002000;
    u32 errors=0, raw=MM(CTRL_SCRATCH);
    MM(CTRL_SCRATCH)=seed^0xa5c31f92;
    u32 check=MM(CTRL_SCRATCH);
    MM(TIMER0_EN)=0;
    MM(TIMER0_RELOAD)=0;
    MM(TIMER0_LOAD)=0xffffffff;
    MM(TIMER0_EN)=1;
    u32 start=now();
    u32 prev=seed;
    for(unsigned i=0;i<1024;i++) {
        prev=prev*1664525u+1013904223u;
        ram[(i*613u+73)&1023u]=prev^(i*0x13ce019fu);
    }
    u32 sum=0, rol=0xf17e5183;
    for(unsigned i=0;i<1024;i++) {
        u32 v=ram[i];
        sum+=v;
        rol=((rol<<5)|(rol>>27))^v;
    }
    prev=seed;
    for(unsigned i=0;i<1024;i++) {
        prev=prev*1664525u+1013904223u;
        if (ram[(i*613u+73)&1023u]!=(prev^(i*0x13ce019fu))) errors++;
    }
    u32 elapsed=start-now();
    MM(TIMER0_EN)=0;
    MM(TIMER0_LOAD)=50000;
    MM(TIMER0_EV_PENDING)=1;
    MM(TIMER0_EN)=1;
    u32 limit=0;
    while (!(MM(TIMER0_EV_PENDING)&1) && limit<20000)limit++;
    u32 event=MM(TIMER0_EV_PENDING);
    MM(TIMER0_EV_PENDING)=1;
    u32 cleared=MM(TIMER0_EV_PENDING);
    MM(TIMER0_EN)=0;
    text("\r\nORBIT7 STAGE ");
    word(seed);word(raw);word(check);word(sum);word(rol);
    word(errors);word(elapsed);word(limit);word(event);word(cleared);word(MM(CTRL_BUS_ERRORS));
    text("\r\nORBIT7 RAM ");
    for(unsigned j=0;j<16;j++)word(ram[j*67]);
    text("\r\nORBIT7 DONE\r\n");
    while(1) { }
}
