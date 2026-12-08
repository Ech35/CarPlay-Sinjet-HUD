/* HUDBASA0 R12: change only the standard/BM cruise set-speed text.
 * Keep R11's vehicle-tested controller and its 112-byte state unchanged.
 * The R11 page wrapper already gives these two themes a private text style;
 * never write to the shared factory style when that allocation fails.
 * Adjustable values: font 20px, text width 32px. The original 24px-high row
 * and its native vertical text placement stay in place beside the 25x18 icon.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};
extern void *r11_page(void *source);
#define SHARED_STYLE 0x20001388u
#define FONT_PX 20u
#define TEXT_WIDTH 32u

__attribute__((used)) void *r12_page(void *source){
    struct Widget *page=r11_page(source);
    if((u32)source!=0x2000187cu&&(u32)source!=0x2000219cu)return page;
    if(!page||page==source)return page;
    for(u32 i=0;i<78&&page[i].kind;i++){
        struct Widget *w=page+i;
        if(w->kind!=6||w->id!=0x46)continue;
        if(!w->text||w->text==SHARED_STYLE)break;
        u8 *style=(u8 *)w->text;
        for(u32 j=0;j<3;j++){
            style[16+j]=FONT_PX;
            *(u16 *)(style+24+8*j)=TEXT_WIDTH;
        }
        w->w=TEXT_WIDTH;
        break;
    }
    return page;
}
