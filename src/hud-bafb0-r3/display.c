/* HUDBAFB0 201018 R3 display repair, rebuilt from the pinned R1 baseline.
 * Stock CAN/engine/motor code and startup RAM stay unchanged. This adapter
 * owns a live clone of common page 5 and its opt-in footer/route widgets.
 * SA0 supplies the capsule mask and 103-pixel car travel. The GUI thread
 * commits geometry and repaints the whole band, including the old car. */
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;
#define BYTE(a) (*(volatile u8 *)(a))
#define HALF(a) (*(volatile u16 *)(a))
#define WORD(a) (*(volatile u32 *)(a))
#define PTR (*(struct State * volatile *)0x20001058u)
#define STOCK_PAGE ((const struct Widget *)0x20000954u)
#define WIDGETS 62u
#define FOOTER_FIRST 56u
#define BAND_INDEX 59u
#define CAR_INDEX 60u
#define GFX 0x20007ca0u
#include "sa0_route_mask.h"
struct Rect {short x,y,w,h;};
struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};
struct State {
    u32 total,remaining,last;u8 strip,dirty,shown,page;
    volatile u32 sequence;
    u32 last_submit,ui_total,ui_done,ui_enabled,ui_commits,paints;
    u32 speed_bucket,speed_unit,published;
    char text[3][32];
    u8 styles[4][56];u32 band[4];u16 car[6];
    struct Widget widgets[WIDGETS];
};
__attribute__((used)) const u32 fb_state_size=sizeof(struct State);
__attribute__((used)) const u32 fb_layout[]={sizeof(struct State),
    __builtin_offsetof(struct State,text),__builtin_offsetof(struct State,widgets),
    __builtin_offsetof(struct State,ui_total),__builtin_offsetof(struct State,ui_done),
    __builtin_offsetof(struct State,ui_enabled),__builtin_offsetof(struct State,ui_commits),
    __builtin_offsetof(struct State,paints)};
_Static_assert(sizeof(struct Widget)==32,"pinned FB0 widget ABI");
_Static_assert(sizeof(((struct State *)0)->car)==12,"picture node pointer required");
extern const struct Widget fb_page[WIDGETS];
extern const u8 ft0[56],ft1[56],ft2[56],cruise[56];
extern const u32 band[4];extern const u16 car[6];
extern void *native_alloc(u32);extern void native_clear(void *,u32);
extern void native_copy(void *,const void *,u32);extern u32 native_clock(void);
extern void *native_gui(void);extern void native_text(void *,u32,const char *);
extern void native_show(void *,u32,u32,u32);extern void native_flush(u32,void *);
extern void native_ratio(void *,u32,u32,u32,u32);extern u32 text_ok(const u8 *,u32);
extern void native_mark_page(void *);
extern void native_solid(void *,u32 *,u32,u32,const struct Rect *,u32);
extern void native_draw_icon(u32);extern void native_sleep(u32);
extern u32 native_is_screen(const void *);
extern u32 native_mutex_take(u32,u32,u32,u32),native_mutex_give(u32,u32,u32,u32);

static struct State *state(void){
    struct State *s=PTR;
    if(!s){
        s=native_alloc(sizeof(*s));if(!s)return 0;
        native_clear(s,sizeof(*s));s->shown=255;s->speed_bucket=255;s->speed_unit=255;
        const u8 *src[4]={ft0,ft1,ft2,cruise};
        for(u32 i=0;i<4;i++)native_copy(s->styles[i],src[i],56);
        native_copy(s->band,band,16);native_copy(s->car,car,12);
        native_copy(s->widgets,fb_page,sizeof(s->widgets));
        for(u32 i=0;i<3;i++)s->widgets[FOOTER_FIRST+i].text=(u32)s->styles[i];
        s->widgets[BAND_INDEX].image=(u32)s->band;
        s->widgets[CAR_INDEX].image=(u32)s->car;
        PTR=s;
    }
    return s;
}

__attribute__((used)) void fb_page_prepare(u32 group){
    if(group!=5)return;struct State *s=state();if(!s)return;
    if(!s->published){
        /* Snapshot on the UI's first lookup, not an earlier radio allocation:
         * original speed updates between allocation and publication survive. */
        native_copy(s->widgets,STOCK_PAGE,56u*sizeof(struct Widget));
        s->widgets[1].x=235;s->widgets[2].x=264;
        s->widgets[23].x=251;s->widgets[23].w=32;
        s->widgets[23].text=(u32)s->styles[3];
        s->published=1;
        /* Invalidate drawing cache; never overwrite the CAN speed itself. */
        HALF(0x20027718u)=0xffffu;BYTE(0x2002771au)=255;
    }
    static const u32 tables[4]={0x20006714u,0x2000686cu,0x200069c4u,0x20006b1cu};
    for(u32 i=0;i<4;i++)WORD(tables[i])=(u32)s->widgets;
    /* A late clone must also stay inside native dirty-region traversal. */
    if(WORD(GFX+0x30)==(u32)STOCK_PAGE){
        WORD(GFX+0x30)=(u32)s->widgets;
        WORD(GFX+0x34)=(u32)&s->widgets[WIDGETS-1];
        for(u32 i=0;i<WIDGETS-1;i++)s->widgets[i].flags|=0xc0;
        WORD(GFX+0x3c)=1;WORD(GFX+0x40)=1;
    }
}
static u32 le32(const u8 *p){return (u32)p[0]|(u32)p[1]<<8|(u32)p[2]<<16|(u32)p[3]<<24;}

__attribute__((used)) u32 fb_receive(u32 channel,const u8 *p,u32 n){
    if(!p||n<1||BYTE(0x200243f1u)>channel)return 0;
    struct State *s=PTR;
    if(p[0]==1&&n>=2&&p[1]==0xe2){
        if(n<5||n>36||p[2]!=2||p[3]>2||p[n-1]||!text_ok(p+4,n-5))return 1;
        s=state();if(s){native_clear(s->text[p[3]],32);native_copy(s->text[p[3]],p+4,n-4);s->last=native_clock();s->dirty=1;}return 1;
    }
    if(p[0]==0x34&&n>=2&&p[1]==0x31){
        if(n!=2&&n!=6)return 1;
        if(n==6&&(p[2]||!(p[3]|p[4]|p[5])))return 1;
        s=state();if(!s)return 1;
        u32 total=n==6?(u32)p[3]|(u32)p[4]<<8|(u32)p[5]<<16:0;
        s->sequence++;
        /* Repeated same-route init must not reset the already received
         * remaining distance. An explicit clear/rebase still starts fresh. */
        if(!total||!s->strip||s->total!=total){s->total=total;s->remaining=total;}
        s->strip=!!total;s->last=native_clock();s->dirty=1;s->sequence++;return 1;
    }
    if(s&&p[0]==1&&n==10&&p[1]==2){
        u32 remaining=le32(p+2),total=le32(p+6);
        if(s->strip&&total&&total<=0xffffffu&&remaining<=total){
            s->sequence++;s->total=total;s->remaining=remaining;s->last=native_clock();s->dirty=1;s->sequence++;
        }
    }
    if(s&&p[0]==1&&n==3&&p[1]==0xe0){
        s->sequence++;native_clear(s->text,sizeof(s->text));
        s->strip=0;s->total=0;s->remaining=0;s->dirty=1;s->sequence++;
    }
    return 0;
}

/* Runs inside the real GUI ratio decoder. Commit bar and car as one update;
 * unrelated native ratio controls continue through the original function. */
__attribute__((used)) u32 fb_ratio_commit(struct Widget *w,u32 total,u32 done){
    struct State *s=PTR;if(!s||w!=&s->widgets[BAND_INDEX])return 0;
    if(total>0xffffffu||done>total)return 1;
    u32 visibility_changed=s->ui_enabled!=!!total;
    s->ui_total=total;s->ui_done=done;s->ui_enabled=!!total;s->ui_commits++;
    u32 offset=total?done*103u/total:0;
    /* FB0's turn-indicator box ends at y=34: a one-pixel lower anchor than
     * SA0 retains all 104 positions while keeping those original boxes clear. */
    s->widgets[CAR_INDEX].y=(short)(137u-offset);
    /* Entire 14x118 band includes old and new car positions. */
    /* The adapter erases its own old pixels, so it must not invalidate the
     * full stock background on every distance change. Show/hide transitions
     * explicitly refresh the native page once, preserving cached speed ink. */
    if(visibility_changed)native_mark_page(s->widgets);
    w->flags|=0xc0;s->widgets[CAR_INDEX].flags|=0xc0;
    return 1;
}

__attribute__((used)) void fb_tick(void){
    struct State *s=PTR;if(!s)return;
    u32 page=BYTE(0x2002770du),now=native_clock();
    if(s->page!=page){
        s->page=(u8)page;s->shown=255;s->dirty=1;
        if(page==5){HALF(0x20027718u)=0xffffu;BYTE(0x2002771au)=255;s->speed_bucket=255;}
    }
    if(page!=5)return;
    u32 valid=WORD(0x200277acu)&&!BYTE(0x20007b19u);
    u32 tpms=BYTE(0x20023cd8u)&&(BYTE(0x200277fau)|BYTE(0x20027802u)|BYTE(0x2002780au)|BYTE(0x20027812u));
    u32 bottom=valid&&!tpms&&(s->text[0][0]|s->text[1][0]|s->text[2][0]);
    u32 seq=s->sequence,total=s->total,remaining=s->remaining,strip=s->strip;
    if((seq&1)||seq!=s->sequence)return;
    u32 progress=valid&&!tpms&&strip&&total,shown=(!!bottom)|((!!progress)<<1);
    u32 elapsed=now-s->last_submit;
    u32 missing=s->ui_total!=total||s->ui_done!=total-remaining;
    u32 retry=progress&&(elapsed>=1000u||(missing&&elapsed>=250u));
    if(!s->dirty&&s->shown==shown&&!retry)return;
    void *g=native_gui();if(!g)return;
    if(s->dirty||((s->shown^shown)&1u))for(u32 i=0;i<3;i++){
        if(bottom)native_text(g,0x60+i,s->text[i]);
        native_show(g,0xc0,0xd0+i,!!bottom);
    }
    native_ratio(g,0xc0,0xd4,progress?total:0,progress?total-remaining:0);
    native_show(g,0xc0,0xd4,!!progress);native_show(g,0xc0,0xd6,!!progress);
    native_flush(0x2766,g);s->shown=(u8)shown;s->dirty=0;s->last_submit=now;
}

/* Queue the same action again after the number of speed digits changes.
 * The native action rectangle and mapping are preserved. This redraws ink
 * that a digit-region clear could otherwise leave partially missing. */
__attribute__((used)) void fb_speed_after(void){
    struct State *s=PTR;if(!s||!s->published)return;
    u32 speed=HALF(0x20027718u),unit=BYTE(0x20023cf2u);
    if(speed==0xffffu)return;
    u32 bucket=unit==1?(speed>=161?3:speed>=17?2:1):(speed>=100?3:speed>=10?2:1);
    if(bucket==s->speed_bucket&&unit==s->speed_unit)return;
    s->speed_bucket=bucket;s->speed_unit=unit;
    if(BYTE(0x2002770du)==5&&WORD(0x200277acu)&&!BYTE(0x20007b19u))native_draw_icon(BYTE(0x20027770u));
}

/* Only the private band uses this pixel adapter. Other widgets call the
 * original painter. The capsule mask is extracted from the SA0 original
 * raster, not newly drawn artwork. Clear the whole car travel band first.
 * Serialize CPU pixels with the existing asynchronous DMA2D pipeline. */
__attribute__((used)) void fb_paint(void *page,u32 *pixels,u32 width,u32 height,
        const struct Rect *r,u32 color,struct Widget *widget){
    struct State *s=PTR;
    if(!s||widget!=&s->widgets[BAND_INDEX]){native_solid(page,pixels,width,height,r,color);return;}
    if(!pixels||!r||!width||!height||width>4096||height>4096)return;
    u32 mutex=WORD(GFX+0x1c);if(!mutex)return;
    native_mutex_take(mutex,0,0xffffffffu,0);
    u32 started=native_clock();
    while(WORD(0x4002b000u)&1u){
        if(native_clock()-started>50u){native_mutex_give(mutex,0,0,0);s->dirty=1;widget->flags|=0xc0;return;}
        native_sleep(1);
    }
    u32 total=s->ui_total,done=s->ui_done;
    u32 gray_rows=total?done*ROUTE_H/total:0;
    for(int y=0;y<r->h;y++)for(int x=0;x<r->w;x++){
        int px=r->x+x,py=r->y+y;if(px<0||py<0||(u32)px>=width||(u32)py>=height)continue;
        u32 value=color;int bx=x-3,by=y-1;
        if(s->ui_enabled&&bx>=0&&bx<ROUTE_W&&by>=0&&by<ROUTE_H&&(route_mask[by]&(1u<<bx)))
            value=(u32)by>=ROUTE_H-gray_rows?0xffb7b7b7u:0xff5386f6u;
        pixels[(u32)py*width+(u32)px]=value;
    }
    if(native_is_screen(pixels))WORD(GFX+4)=1;
    s->paints++;native_mutex_give(mutex,0,0,0);
}
static const u16 car_descriptor[4]={0x402e,0x402e,0x402e,0x402e};
__attribute__((used)) const void *fb_car_descriptor(void){return car_descriptor;}
__attribute__((used)) u32 fb_car_name(char *out,u32 capacity){
    static const char path[]="naviInfo.pak>lightColumnCar.png";
    if(capacity<sizeof(path))return 0;native_copy(out,path,sizeof(path));return 1;
}
