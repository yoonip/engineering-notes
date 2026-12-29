/* AX7015B UART0. Hardware instrumentation for the installed SDT example.
   H stored at +0x8000. 64 IRQ records of 16 words at +0x9000;
   64 callback records of 12 words at +0xa000. No logging over the UART. */
#include "xparameters.h"
#include "xscugic.h"
#include "xuartps.h"
#include "xil_io.h"
#include "xinterrupt_wrap.h"
#define H ((volatile u32*)0x0f028000U)
#define ARGS ((const volatile u32*)0x0f027f00U)
#define U 0xe0000000U
#define R(n) Xil_In32(U+(n))
#define W(n,v) Xil_Out32(U+(n),(v))
#define G(n) Xil_In32(0xf8f00000U+(n))
#define P(n,v) Xil_Out32(0xf8f00000U+(n),(v))
#define IRQBIT (1U<<27)
#define DONE 0x444f4e45U
#define WAIT_LIMIT 0x8654
static XScuGic gic;
static inline void bar(void){__asm__ volatile("dsb sy\nisb":::"memory");}
static inline void on(void){__asm__ volatile("dsb sy\ncpsie i\nisb":::"memory");}
static inline void off(void){__asm__ volatile("cpsid i\nisb":::"memory");}
static inline u32 now(void){return G(0x200);}
static int poll(u32 a,u32 m,u32 v){u32 t=now();do{if((R(a)&m)==v)return 1;}while(now()-t<1083333U);return 0;}
static int reset(void){W(12,0x3fff);W(0,0x128);W(0,0x12b);return poll(0,3,0);}
static void wait_ticks(u32 ticks){
 u32 start=now(),k=0;
 while(now()-start<ticks){if(++k>30000000U){H[9]=10;break;}}
}
void __wrap_usleep(unsigned long us){
 if(us!=1U){H[9]=11;return;}
 wait_ticks(109U);
}
static int interrupted(void){
 if(H[9]||now()-H[42]>35000000U){H[43]=1;return 1;}
 return 0;
}
u32 __wrap_Xil_WaitForEvent(UINTPTR a,u32 mask,u32 event,u32 limit){
 if(a!=U+44U||mask!=2U||event!=0U||limit!=1000000U){H[9]=12;return XST_FAILURE;}
 u32 start=now();
 do{if((Xil_In32(a)&mask)==event)return XST_SUCCESS;__wrap_usleep(1U);}while(now()-start<108333333U);
 return XST_FAILURE;
}
extern void Once_InterruptHandler(XUartPs*);
static int local_setup(void*,void*,u32,UINTPTR,u16);
static void install_cb(XUartPs*,XUartPs_Handler,void*);
static u32 measured_send(XUartPs*,u8*,u32);
#define TESTAPP_GEN 1
#define XSetupInterruptSystem local_setup
#define XUartPs_SetHandler install_cb
#define XUartPs_Send measured_send
#include "bounded_example.inc"
#undef XUartPs_Send
#undef XUartPs_SetHandler
#undef XSetupInterruptSystem
/* No changes to the example Handler. The wrapper records counters around it. */
static void trace_callback(void*ref,u32 event,u32 count){
 u32 i=H[7]++;
 if(i>=64U){H[9]=1;W(12,0x3fff);return;}
 volatile u32*c=H+2048+12*i;
 c[0]=H[6];c[1]=event;c[2]=count;c[3]=UartPs.ReceiveBuffer.RemainingBytes;
 c[4]=UartPs.ReceiveBuffer.RequestedBytes;c[5]=UartPs.SendBuffer.RemainingBytes;
 c[6]=now();c[7]=TotalReceivedCount;
 Handler(ref,event,count);
 c[8]=TotalReceivedCount;c[9]=TotalSentCount;c[10]=TotalErrorCount;c[11]=DONE;bar();
}
static void install_cb(XUartPs*p,XUartPs_Handler cb,void*ref){
 if(p!=&UartPs||cb!=(XUartPs_Handler)Handler||ref!=p)H[9]=2;
 XUartPs_SetHandler(p,ARGS[1]?(XUartPs_Handler)trace_callback:cb,ref);
 H[31]=1;
}
static void unexpected(void*unused){(void)unused;H[9]=3;W(12,0x3fff);bar();}
static int local_setup(void*ref,void*fn,u32 id,UINTPTR parent,u16 pri){
 (void)pri;
 if(ref!=&UartPs||fn!=(void*)&XUartPs_InterruptHandler||id!=0x401b||parent!=0xf8f01000U)return XST_FAILURE;
 Xil_InterruptHandler h=ARGS[0]?(Xil_InterruptHandler)Once_InterruptHandler:(Xil_InterruptHandler)XUartPs_InterruptHandler;
 if(XScuGic_Connect(&gic,59,h,&UartPs))return XST_FAILURE;
 P(0x104,0x40);P(0x1438,0x20a0a0a0);P(0x1104,IRQBIT);bar();
 H[32]=1;
 if(G(0x104)!=64||G(0x1104)!=0x08000820)return XST_FAILURE;
 on();
 return XST_SUCCESS;
}
static u32 measured_send(XUartPs*p,u8*b,u32 n){
 const u32 sc=ARGS[1];
 if(n!=100U||b!=SendBuffer||p!=&UartPs){H[9]=4;return 0;}
 H[33]=R(16);H[34]=R(20);H[35]=R(4);H[36]=R(24);H[37]=R(52);
 H[38]=R(32);H[39]=R(28);H[40]=p->ReceiveBuffer.RemainingBytes;
 H[41]=p->Config.InputClockHz;H[42]=now();
 if(sc==2||sc==3)off();
 u32 sent=XUartPs_Send(p,b,n);
 H[44]=sent;H[45]=p->SendBuffer.RemainingBytes;H[46]=R(16);H[47]=now();
 if(sc==2){/* CPU IRQ blocked until the first TX load drains. */
  wait_ticks(9000000U);H[48]=R(44);H[49]=R(20);H[50]=R(16);
  H[51]=p->SendBuffer.RemainingBytes;H[52]=now();on();
 }else if(sc==3){/* Delay only RX. TX FIFO refill still needs TXEMPTY. */
  W(12,0x1e5U);bar();on();
  while(TotalSentCount!=100&&now()-H[42]<18000000U&&!H[9])bar();
  wait_ticks(600000U);off();H[48]=R(44);H[49]=R(20);H[50]=R(16);
  H[51]=p->SendBuffer.RemainingBytes;H[52]=now();H[53]=TotalSentCount;
  W(8,H[33]&0x1e5U);bar();on();
 }
 return sent;
}
void dispatch(void){
 const u32 sc=ARGS[1];
 u32 n=H[6]++;
 if(n>=64U){H[9]=5;W(12,0x3fff);P(0x1184,IRQBIT);bar();return;}
 volatile u32*t=H+1024+16*n;
 t[0]=now();t[1]=R(16);t[2]=R(20);t[3]=UartPs.SendBuffer.RemainingBytes;
 t[4]=UartPs.ReceiveBuffer.RemainingBytes;t[5]=H[7];
 if(sc>=4&&sc<=7&&!H[54]&&UartPs.SendBuffer.RequestedBytes==100U&&
    t[3]==0&&t[4]>=8&&t[4]<=64&&(t[1]&t[2]&1U)){
  H[54]=n+1;
  if(sc==7)W(12,0x100U);
  wait_ticks(6200000U);
 }
 t[6]=R(16);t[7]=R(20);t[8]=R(44);t[9]=now();
 XScuGic_InterruptHandler(&gic);
 t[10]=R(20);t[11]=UartPs.SendBuffer.RemainingBytes;
 t[12]=UartPs.ReceiveBuffer.RemainingBytes;t[13]=H[7];t[14]=now();t[15]=DONE;bar();
}
static u32 ready(void){
 XScuGic_Config*gc=XScuGic_LookupConfig(XPAR_XSCUGIC_0_BASEADDR);
 if(!gc||gc->CpuBaseAddress!=0xf8f00100U||gc->DistBaseAddress!=0xf8f01000U)return 2;
 if(G(0x100)!=1||G(0x104)!=0xf0||G(0x1000)!=1||G(0x1100)!=0x2800ffff||G(0x1104)!=0x820||G(0x1108)!=0)return 3;
 if(G(0x1438)!=0xa0a0a0a0||G(0x1838)!=0x01010101||G(0x1204)||G(0x1304))return 4;
 if(R(0)!=0x128||R(4)||R(16)||R(20)||R(24)!=0x28b||R(28)||R(32)!=32||R(52)!=15)return 5;
 gic.Config=gc;gic.IsReady=XIL_COMPONENT_IS_READY;
 for(u32 i=0;i<XSCUGIC_MAX_NUM_INTR_INPUTS;i++){gc->HandlerTable[i].Handler=unexpected;gc->HandlerTable[i].CallBackRef=NULL;}
 XUartPs_Config*q=XUartPs_LookupConfig(U);
 if(!q||q->BaseAddress!=U||q->IntrId!=0x401b||q->InputClockHz!=100000000U)return 6;
 if(TotalReceivedCount||TotalSentCount||TotalErrorCount||XUARTPS_BASEADDRESS!=U)return 7;
 H[13]=1;
 if(!reset())return 8;
 W(4,0x220);bar();
 return 0;
}
void measure(void){
 H[0]=0;H[1]=0xabcdef01;H[2]=now();H[4]=ARGS[0];H[5]=ARGS[1];
 if(ARGS[1]>8||ARGS[0]!=(u32)(ARGS[1]==5||ARGS[1]==8)||ARGS[2]!=0x86a91901U){H[3]=1;goto end;}
 H[3]=ready();
 if(!H[3]){
  int rc=UartPsIntrExample(&UartPs,XUARTPS_BASEADDRESS);
  off();H[8]=(u32)rc;H[10]=TotalSentCount;H[11]=TotalReceivedCount;H[12]=TotalErrorCount;
  H[14]=UartPs.ReceiveBuffer.RemainingBytes;H[15]=UartPs.SendBuffer.RemainingBytes;
  H[16]=R(16);H[17]=R(20);H[55]=R(44);H[56]=now();
  volatile u8*src=(volatile u8*)(H+256),*dst=(volatile u8*)(H+320);
  for(u32 i=0;i<100;i++){src[i]=SendBuffer[i];dst[i]=RecvBuffer[i];if(src[i]!=dst[i])H[57]++;}
  if(H[9]||!H[31]||!H[32]||!H[42]||H[41]!=100000000U)H[3]=15;
 }
end:
 off();
 if(H[13]){
  W(12,0x3fff);P(0x1184,IRQBIT);bar();
  H[18]=reset();W(28,0);W(32,32);W(24,0x28b);W(52,15);W(0,0x128);W(20,R(20)&0x3fff);W(4,0);bar();
  P(0x1284,IRQBIT);P(0x1438,0xa0a0a0a0);P(0x104,0xf0);bar();
 }
 H[19]=G(0x1204);H[20]=G(0x1304);H[21]=R(16);H[22]=R(20);H[23]=now();
 if(!H[3]&&(H[18]!=1||H[19]||H[20]||H[21]||H[22]))H[3]=35;
 bar();H[1]=DONE;bar();
}
