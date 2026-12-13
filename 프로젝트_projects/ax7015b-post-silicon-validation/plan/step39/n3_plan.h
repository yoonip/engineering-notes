/* Step39: validate small metadata first, then emit into caller-owned storage. */
#ifndef N3_PLAN_H
#define N3_PLAN_H
#ifdef __KERNEL__
#include <linux/types.h>
#include <linux/string.h>
typedef u64 n3_u64; typedef u32 n3_u32;
#else
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
typedef uint64_t n3_u64; typedef uint32_t n3_u32;
#endif
#define N3_MAX 16u
#define N3_PAGE 4096u
#define N3_GUARD 128u
#define N3_H2C_HEAD 128u
#define N3_DESC_SIZE 32u
struct n3_input {
 n3_u64 desc_page, source_page, destination_page;
 n3_u32 mask_bits, count, src_offset, dst_offset, card_offset;
 n3_u32 length[N3_MAX];
};
struct n3_plan {
 n3_u32 count, total, head_offset[2], head_adj;
 n3_u32 words[2][N3_MAX][8];
};
struct n3_layout { n3_u32 total, head_offset[2], head_adj; };
static inline bool n3_validate(struct n3_layout *out, const struct n3_input *x) {
 if(!out || !x || x->count<1 || x->count>N3_MAX || (x->mask_bits!=32 && x->mask_bits!=64)) return false;
 n3_u64 mask=x->mask_bits==32?((n3_u64)0xffffffffU):(~(n3_u64)0);
 n3_u64 pages[3]={x->desc_page,x->source_page,x->destination_page};
 for(unsigned i=0;i<3;i++) {
  if(!pages[i] || (pages[i]&4095u) || pages[i]>mask-4095u) return false;
  for(unsigned j=0;j<i;j++) if(pages[i]==pages[j]) return false;
 }
 if(x->src_offset<N3_GUARD || x->dst_offset<N3_GUARD || x->src_offset> N3_PAGE-N3_GUARD || x->dst_offset>N3_PAGE-N3_GUARD || x->card_offset>=N3_PAGE || ((x->src_offset|x->dst_offset|x->card_offset)&7u)) return false;
 n3_u32 total=0;
 for(unsigned i=0;i<x->count;i++) {
  n3_u32 l=x->length[i];
  if(!l || (l&7u) || l>N3_PAGE-total) return false;
  total+=l;
 }
 for(unsigned i=x->count;i<N3_MAX;i++) if(x->length[i]) return false;
 if(total>N3_PAGE-N3_GUARD-x->src_offset || total>N3_PAGE-N3_GUARD-x->dst_offset || total>N3_PAGE-x->card_offset) return false;
 struct n3_layout m={.total=total,.head_offset={N3_H2C_HEAD,x->count<=2?256u:1024u},.head_adj=x->count-1u};
 if(m.head_offset[0]+x->count*32u>m.head_offset[1] || m.head_offset[1]+x->count*32u>N3_PAGE) return false;
 *out=m;return true;
}
/* Internal: call only after n3_validate on the same immutable input. */
static inline void n3_emit_validated(struct n3_plan *p, const struct n3_input *x, const struct n3_layout *m) {
 memset(p,0,sizeof(*p));
 p->count=x->count;p->total=m->total;p->head_offset[0]=m->head_offset[0];p->head_offset[1]=m->head_offset[1];p->head_adj=m->head_adj;
 for(unsigned d=0;d<2;d++) {
  n3_u32 off=0;
  for(unsigned i=0;i<x->count;i++) {
   bool last=i==x->count-1u;
   n3_u64 card=x->card_offset+off;
   n3_u64 sa=d?card:x->source_page+x->src_offset+off;
   n3_u64 da=d?x->destination_page+x->dst_offset+off:card;
   n3_u64 next=last?0:x->desc_page+p->head_offset[d]+(i+1u)*32u;
   /* Nxt_adj counts descriptors after the NEXT descriptor, not after current. */
   n3_u32 adj=last?0:x->count-i-2u;
   n3_u32 *w=p->words[d][i];
   w[0]=0xad4b0000u|(adj<<8)|(last?3u:0u);w[1]=x->length[i];
   w[2]=(n3_u32)sa;w[3]=(n3_u32)(sa>>32);w[4]=(n3_u32)da;w[5]=(n3_u32)(da>>32);
   w[6]=(n3_u32)next;w[7]=(n3_u32)(next>>32);off+=x->length[i];
  }
 }
}
static inline bool n3_build(struct n3_plan *out, const struct n3_input *x) {
 struct n3_layout m;
 if(!out || !n3_validate(&m,x))return false;
 n3_emit_validated(out,x,&m);return true;
}
#endif
