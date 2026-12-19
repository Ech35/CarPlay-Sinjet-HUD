/* HUDBACA0 261127 R1: use the existing CA0 clock, capsule, offset nodes
 * and timed message panel. Only the three generic footer fields are added.
 * Original CAN, engine, settings persistence and startup RAM are untouched.
 * Layout constants below reserve the full native car travel corridor. */
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;
#define BYTE(a) (*(volatile u8 *)(a))
#define WORD(a) (*(volatile u32 *)(a))
#define PTR (*(struct State * volatile *)0x20002180u)
struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};
struct State {u32 source;u8 reserved,dirty,shown,page;char value[3][32];u8 styles[5][56];struct Widget widgets[78];};
__attribute__((used)) const u32 ca_state_size=sizeof(struct State);
extern void *native_alloc(u32);extern void native_copy(void *,const void *,u32);
extern void native_clear(void *,u32);extern void *native_gui(void);
extern void native_text(void *,u32,const char *);extern void native_show(void *,u32,u32,u32);
extern void native_flush(u32,void *);extern u32 text_ok(const u8 *,u32);
static struct State *state(void){
    struct State *s=PTR;if(s)return s;
    s=native_alloc(sizeof(*s));if(!s)return 0;
    native_clear(s,sizeof(*s));s->shown=255;
    static const u8 align[4]={1,2,4,1};
    for(u32 i=0;i<4;i++){native_copy(s->styles[i],(void *)0x2000154cu,56);*(u16 *)s->styles[i]=0x60+i;s->styles[i][2]=align[i];}
    native_copy(s->styles[4],(void *)0x20001388u,56);
    for(u32 i=0;i<3;i++){s->styles[4][16+i]=20;*(u16 *)(s->styles[4]+24+8*i)=32;}
    PTR=s;return s;
}
__attribute__((used)) void *ca_page(void *source){
    u32 p=(u32)source;
    if(p!=0x2000187cu&&p!=0x2000219cu&&p!=0x20002adcu)return source;
    struct State *s=state();if(!s)return source;
    if(s->source!=p){
        u32 n=p==0x2000187cu?72:73;
        /* Copy the live original page, preserving its speed visibility. */
        native_copy(s->widgets,source,n*32);native_clear(s->widgets+n,5*32);
        for(u32 i=0;i<n;i++){
            struct Widget *w=s->widgets+i;
            if(w->id==0xb4||w->id==0xb5||w->id==0xb6)w->x+=8;
            if(w->id==0xb6)w->y+=1; /* avoid the stock upper turn-indicator row */
            if(w->id==0x46){w->x=p==0x20002adcu?147:251;w->w=32;w->text=(u32)s->styles[4];}
            if(p==0x20002adcu&&w->id==0x45)w->x-=2; /* keep cruise icon/text spacing */
            if(p==0x20002adcu&&(w->id==0x48||w->id==0x49||w->id==0x4d))w->x-=8;
            if(p==0x20002adcu&&w->id==0x96)w->x-=4; /* auto-hold clears car, preserves arrow ink */
        }
        static const short widths[4]={62,44,76,9},xs[4]={76,142,190,66};
        for(u32 i=0;i<4;i++){
            for(u32 j=0;j<3;j++)*(u16 *)(s->styles[i]+24+8*j)=widths[i];
            struct Widget *w=s->widgets+n+i;
            w->kind=6;w->id=0xd0+i;w->x=xs[i];w->y=144;w->w=widths[i];w->h=16;w->text=(u32)s->styles[i];
        }
        /* Native speed and gear redraw flags; do not change CAN values. */
        BYTE(0x2002c696u)=1;BYTE(0x2002c698u)=1;
        s->source=p;s->dirty=1;s->shown=255;
    }
    return s->widgets;
}
/* V2: 01 E2 02 slot scalar-UTF8 NUL. Each slot owns at most 31 bytes.
 * A guarded packet is validated before any state mutation. */
__attribute__((used)) u32 ca_receive(const u8 *p,u32 n){
    if(!p||n<2)return 0;
    if(p[0]==1&&p[1]==0xe0&&n==3){
        struct State *s=PTR;if(s){native_clear(s->value,sizeof(s->value));s->dirty=1;}return 0;
    }
    if(p[0]!=1||p[1]!=0xe2)return 0;
    if(n-5>31||p[2]!=2||p[3]>2||p[n-1]||!text_ok(p+4,n-5))return 1;
    struct State *s=state();if(s){native_copy(s->value[p[3]],p+4,n-4);s->dirty=1;}return 1;
}
__attribute__((used)) void ca_tick(void){
    struct State *s=PTR;if(!s)return;
    u32 page=BYTE(0x2002c681u),show=0;
    if(page==7&&(s->value[0][0]|s->value[1][0]|s->value[2][0])&&WORD(0x2002c840u)&&!BYTE(0x20026a48u)){
        u32 tpms=BYTE(0x20026b10u)&&(BYTE(0x2002caa6u)|BYTE(0x2002caaeu)|BYTE(0x2002cab6u)|BYTE(0x2002cabeu));
        show=!tpms;
    }
    if(s->page!=page){s->page=(u8)page;s->dirty=1;s->shown=255;}
    if(!s->dirty&&s->shown==show)return;
    if(page!=7){s->shown=(u8)show;return;}
    void *g=native_gui();if(!g)return;
    for(u32 i=0;i<4;i++){
        const char *v=i<3?s->value[i]:s->value[0][0]=='<'?"<":"";
        if(i==0&&*v=='<')v++;
        if(show)native_text(g,0x60+i,v);
        native_show(g,0xc0,0xd0+i,show);
    }
    native_flush(0x2766,g);s->shown=(u8)show;s->dirty=0;
}
