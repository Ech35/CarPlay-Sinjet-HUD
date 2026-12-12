/* HUDBAFB0 R2a: opt-in Bluetooth footer V2 and a native two-colour route strip.
 * No CAN hook, clock, message popup or engine-control code. Exact FB0 addresses
 * are pinned by build.py. Original widgets/styles remain at their RAM addresses.
 * One bounded allocation is owned by the UI/receiver task for this boot only. */
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;
#define BYTE(a) (*(volatile u8 *)(a))
#define WORD(a) (*(volatile u32 *)(a))
#define PTR (*(struct State * volatile *)0x20001058u)
struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};
/* Native picture style is 12 bytes: three u16 image IDs, one reserved
 * u16, then a u32 optional image-node list pointer at +8. This is
 * distinct from the separate 8-byte logical-picture lookup result.
 * R2 omitted the final word; never shorten this storage again. */
struct State {u32 total,remaining,last;u8 strip,dirty,shown,page;char text[3][32];
    u8 styles[4][56];u32 bars[2][4];u16 car[6];struct Widget widgets[63];};
_Static_assert(sizeof(((struct State *)0)->car)==12,"native picture style must include its node pointer");
extern const struct Widget fb_page[63];
extern const u8 ft0[56],ft1[56],ft2[56],cruise[56];
extern const u32 blue[4],gray[4];extern const u16 car[6];
extern void *native_alloc(u32);extern void native_clear(void *,u32);
extern void native_copy(void *,const void *,u32);extern u32 native_clock(void);
extern void *native_gui(void);extern void native_text(void *,u32,const char *);
extern void native_show(void *,u32,u32,u32);extern void native_flush(u32,void *);
extern void native_ratio(void *,u32,u32,u32,u32);extern u32 text_ok(const u8 *,u32);
static struct State *state(void){
    struct State *s=PTR;if(!s){s=native_alloc(sizeof(*s));if(s){
        native_clear(s,sizeof(*s));s->shown=255;
        const u8 *src[4]={ft0,ft1,ft2,cruise};
        for(u32 i=0;i<4;i++)native_copy(s->styles[i],src[i],56);
        native_copy(s->bars[0],blue,16);native_copy(s->bars[1],gray,16);native_copy(s->car,car,12);
        native_copy(s->widgets,fb_page,sizeof(s->widgets));
        s->widgets[23].text=(u32)s->styles[3];
        for(u32 i=0;i<3;i++)s->widgets[56+i].text=(u32)s->styles[i];
        s->widgets[59].image=(u32)s->bars[0];s->widgets[60].image=(u32)s->bars[1];s->widgets[61].image=(u32)s->car;
        PTR=s;
    }}
    return s;
}
/* The stock GUI mutates widget tails/flags and styles. Publish only a writable
 * heap clone before the original group-5 lookup/constructor executes. Allocation
 * failure leaves all stock table pointers and the original page usable. */
__attribute__((used)) void fb_page_prepare(u32 group){
    if(group!=5)return;struct State *s=state();if(!s)return;
    static const u32 tables[4]={0x20006714u,0x2000686cu,0x200069c4u,0x20006b1cu};
    for(u32 i=0;i<4;i++)WORD(tables[i])=(u32)s->widgets;
}
static u32 le32(const u8 *p){return (u32)p[0]|(u32)p[1]<<8|(u32)p[2]<<16|(u32)p[3]<<24;}
/* Return 1 only for new handled command families. Stock route distance/start
 * commands are observed then returned to the original dispatcher unchanged. */
__attribute__((used)) u32 fb_receive(u32 channel,const u8 *p,u32 n){
    if(!p||n<1||BYTE(0x200243f1u)>channel)return 0;
    struct State *s=PTR;
    if(s)s->last=native_clock();
    if(p[0]==1&&n>=2&&p[1]==0xe2){
        if(n<5||n>36||p[2]!=2||p[3]>2||p[n-1]||!text_ok(p+4,n-5))return 1;
        s=state();if(s){native_clear(s->text[p[3]],32);native_copy(s->text[p[3]],p+4,n-4);s->last=native_clock();s->dirty=1;}return 1;
    }
    if(p[0]==0x34&&n>=2&&p[1]==0x31){
        if(n!=2&&n!=6)return 1;
        if(n==6&&(p[2]||!(p[3]|p[4]|p[5])))return 1;
        s=state();if(s){s->total=n==6?(u32)p[3]|(u32)p[4]<<8|(u32)p[5]<<16:0;
            s->remaining=s->total;s->strip=!!s->total;s->last=native_clock();s->dirty=1;}return 1;
    }
    if(s&&p[0]==1&&n==10&&p[1]==2){
        u32 r=le32(p+2),t=le32(p+6);
        if(s->strip&&t&&t<=0xffffffu&&r<=t){s->total=t;s->remaining=r;s->dirty=1;}
    }
    if(s&&p[0]==1&&n==3&&p[1]==0xe0){
        native_clear(s->text,sizeof(s->text));s->strip=0;s->total=0;s->remaining=0;s->dirty=1;
    }return 0;
}
/* GUI group C0 is the stock common overlay group shared by the four themes.
 * A solid blue native bar sits beneath a grey completed portion. All controls
 * start hidden and are only shown on page 5 with stock Bluetooth guidance on.
 * Match native TPMS warning/debug conditions; menus never get the new line. */
__attribute__((used)) void fb_tick(void){
    struct State *s=PTR;if(!s)return;
    u32 page=BYTE(0x2002770du),valid=page==5&&WORD(0x200277acu)&&!BYTE(0x20007b19u);
    u32 tpms=BYTE(0x20023cd8u)&&(BYTE(0x200277fau)|BYTE(0x20027802u)|BYTE(0x2002780au)|BYTE(0x20027812u));
    u32 bottom=valid&&!tpms&&(s->text[0][0]|s->text[1][0]|s->text[2][0]);
    u32 progress=valid&&s->strip&&s->total;
    u32 shown=(!!bottom)|((!!progress)<<1);
    if(s->page!=page){s->page=page;s->shown=255;s->dirty=1;}
    if(page!=5)return;
    if(!s->dirty&&s->shown==shown)return;
    void *g=native_gui();if(!g)return;
    for(u32 i=0;i<3;i++){
        if(bottom)native_text(g,0x60+i,s->text[i]);
        native_show(g,0xc0,0xd0+i,!!bottom);
    }
    if(progress){
        native_ratio(g,0xc0,0xd4,100,100);
        /* 24-bit metre bound makes the 64-bit percentage unnecessary here. */
        u32 done=s->total-s->remaining;
        u32 percent=done*100u/s->total;
        native_ratio(g,0xc0,0xd5,100,percent);
    }
    for(u32 i=4;i<=6;i++)native_show(g,0xc0,0xd0+i,!!progress);
    native_flush(0x2766,g);s->shown=shown;s->dirty=0;
}
/* Reuse the approved stock SA0 car glyph, copied byte-for-byte as one extra
 * FB0 image. Ordinary 40..85 icon mappings keep their existing R1 trampolines. */
static const u16 car_descriptor[4]={0x402e,0x402e,0x402e,0x402e};
__attribute__((used)) const void *fb_car_descriptor(void){return car_descriptor;}
__attribute__((used)) u32 fb_car_name(char *out,u32 capacity){
    static const char path[]="naviInfo.pak>lightColumnCar.png";
    if(capacity<sizeof(path))return 0;native_copy(out,path,sizeof(path));return 1;
}
