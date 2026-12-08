/* HUDBASA0 R11：每轮正常点火后，有限代按一次 i-stop OFF。
 * 用户审核规则：不看车速、不因人工按键位让行、不设额外 RPM 上限。
 * 仍要求有效/新鲜报文、RPM>500、稳定1秒，按住2.2秒后有界松开。
 * 没有可靠的关闭反馈；完成发送不等于车辆确认关闭。
 * 下列时长沿用原生1000-Hz时钟。维护时只在此处调整策略常量。
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define BYTE(a) (*(volatile u8 *)(a))
#define WORD(a) (*(volatile u32 *)(a))
#define ENABLE BYTE(0x20026b45u)
#define PTR (*(struct State * volatile *)0x20002184u)
#define RPM_THRESHOLD 500u
#define OFF_CONFIRM 500u
#define STABLE_TICKS 1000u
#define START_WINDOW 15000u
#define HOLD_TICKS 2200u
#define SEND_INTERVAL 5u
#define MAX_PRESS_FRAMES 450u
#define KEY_FRESH 1000u
#define RPM_FRESH 500u
#define SWITCH_FRESH 250u
enum { WAIT=0, ARMED=1, PRESS=2, RELEASE=3, DONE=4, WAIT_RPM=5 };
enum { IDLE=0, SENT=1, STALE=3, TIMEOUT=4, CANCEL=5, DISABLED=6 };
struct Frame { u32 id, ext; u8 ide,rtr,dlc,data[8]; };
struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};
struct State {
    u32 key_tick,rpm_tick,switch_tick,start_tick,stable_tick,press_tick,tx_tick;
    u16 rpm,unused_speed,count; /* 保留旧布局槽位，但从不读写车速字段。 */
    u8 key,valid,phase,reason,cycle,window,releases,off_pending;
    u8 payload[8];
    u8 cruise_style[56] __attribute__((aligned(4)));
    u32 off_tick; /* 新增4字节，原有巡航文字样式仍位于+52。 */
};
extern void *native_alloc(u32);
extern void native_clear(void *,u32);
extern void native_copy(void *,const void *,u32);
extern u32 native_clock(void);
extern u32 native_can(u32,u32,u32,const void *);
extern void native_menu_render(void);
extern void native_normalize(void);
extern void *old_footer_page(void *);

static struct State *state(void){
    struct State *s=PTR;
    if(!s){
        s=native_alloc(sizeof(*s));
        if(!s)return s;
        native_clear(s,sizeof(*s));s->key=255;
        native_copy(s->cruise_style,(void *)0x20001388u,56);
        for(u32 i=0;i<3;i++)*(u16 *)(s->cruise_style+24+8*i)=36;
        PTR=s;
    }
    return s;
}

/* 显示部分沿用R10/R10a：仅标准/BM巡航数字使用36px私有样式。 */
__attribute__((used)) void *r11_page(void *source){
    void *page=old_footer_page(source);
    if((u32)source==0x2000187cu||(u32)source==0x2000219cu){
        struct State *s=state();
        if(s&&page!=source){
            struct Widget *w=page;
            for(u32 i=0;i<73;i++)if(w[i].id==0x46){w[i].text=(u32)s->cruise_style;break;}
        }
    }
    return page;
}

/* 开关0=关闭、2=明确开启。保留正常保存机制，旧隐藏开关1不自动启用。 */
__attribute__((used)) void r11_loaded(void){
    native_normalize();
    if(ENABLE!=2)ENABLE=0;
}

__attribute__((used)) void r11_toggle(void){
    ENABLE=ENABLE==2?0:2;
    struct State *s=state();
    if(s){
        /* 中途开启不补按；中途关闭交给周期任务结束按住并有界松开。 */
        if(s->phase!=PRESS&&s->phase!=RELEASE){s->phase=DONE;s->reason=DISABLED;}
        s->stable_tick=0;
    }
    native_menu_render();
}

/* 仅观察收到的原报文，不在接收钩子发送CAN，不改原厂原始缓存。
 * 确认OFF/ACC至少500ms才复位本轮去重；低电源一出现就立即停止代按。
 * 首次直接看到START可识别启动，首次仅看到ON则不猜测补按。
 */
__attribute__((used)) void r11_observe(const struct Frame *f){
    if(f->ide||f->rtr||f->dlc!=8||(f->id!=0x50&&f->id!=0x202&&f->id!=0x9e))return;
    u32 all_ff=1;
    for(u32 i=0;i<8;i++)if(f->data[i]!=255){all_ff=0;break;}
    if(all_ff)return;
    struct State *s=state();if(!s)return;
    u32 now=native_clock();
    if(f->id==0x50){
        u8 old=s->key;
        u32 old_tick=s->key_tick;
        s->key=f->data[0]&3;s->key_tick=now;s->valid|=1;
        if(s->key<2){
            s->phase=WAIT;s->reason=IDLE;s->stable_tick=0;s->window=0;
            if(!s->off_pending||old>=2||now-old_tick>KEY_FRESH){
                s->off_tick=now;s->off_pending=1;
            }else if(now-s->off_tick>=OFF_CONFIRM){
                s->off_pending=2;s->cycle=0;
            }
        }else{
            u32 start=!s->cycle&&(s->off_pending==2||(s->key==3&&old!=3));
            s->off_pending=0;
            if(start){
                s->cycle=1;s->window=0;s->stable_tick=0;
                /* 不借用本轮启动前的旧转速开启窗口。 */
                s->valid&=~2u;
                s->phase=ENABLE==2?WAIT_RPM:DONE;s->reason=IDLE;
            }
        }
    }else if(f->id==0x202){
        u16 raw=(u16)f->data[0]<<8|f->data[1];
        s->rpm=raw>>2;s->rpm_tick=now;
        /* FFFF是明确无效值；车速字节完全不参与有效性及触发判断。 */
        if(raw==65535)s->valid&=~2u;
        else{
            s->valid|=2;
            if(s->phase==WAIT_RPM&&ENABLE==2&&s->key>=2&&
               now-s->key_tick<=KEY_FRESH&&s->rpm>RPM_THRESHOLD){
                s->start_tick=now;s->window=1;s->stable_tick=0;s->phase=ARMED;
            }
        }
    }else{
        /* 按键位=1也照常更新底稿，不作为人工介入或取消条件。
         * 允许本地发送回送进入此处；emit总会显式覆盖按下/松开位。 */
        native_copy(s->payload,f->data,8);s->switch_tick=now;s->valid|=4;
    }
}

static u32 fresh(struct State *s,u32 now){
    return s->valid==7&&s->key>=2&&
        now-s->key_tick<=KEY_FRESH&&now-s->rpm_tick<=RPM_FRESH&&
        now-s->switch_tick<=SWITCH_FRESH;
}

static u32 releasable(struct State *s,u32 now){
    return (s->valid&5)==5&&s->key>=2&&now-s->key_tick<=KEY_FRESH&&
        now-s->switch_tick<=SWITCH_FRESH;
}

static void emit(struct State *s,u32 now,u32 pressed){
    u8 data[8];native_copy(data,s->payload,8);
    data[0]=(data[0]&~4u)|(pressed?4:0);
    native_can(0x9e,0,8,data);s->tx_tick=now;
}

/* 不存在车速/人工按键分支。正常完成、取消或超时均消耗本轮机会。
 * 按住中RPM<=500、失去必要信息、关闭功能时，条件允许则补发松开。
 * 关电源由observe立即停止，且不会在OFF/ACC下继续强发CAN。
 */
__attribute__((used)) void r11_tick(void){
    WORD(0x20029568u)=0;WORD(0x20029570u)=0;WORD(0x20029574u)=0;
    *(volatile u16 *)0x2002956cu=0;
    struct State *s=PTR;if(!s)return;
    u32 now=native_clock(),good=fresh(s,now);
    if(s->phase==PRESS&&(ENABLE!=2||!good||s->rpm<=RPM_THRESHOLD)){
        s->phase=RELEASE;s->reason=ENABLE==2?CANCEL:DISABLED;s->releases=0;
    }
    if(s->phase==RELEASE){
        if(!releasable(s,now)){s->phase=DONE;return;}
        if(now-s->tx_tick>=SEND_INTERVAL){
            emit(s,now,0);
            if(++s->releases>=3)s->phase=DONE;
        }
        return;
    }
    if(ENABLE!=2&&(s->phase==ARMED||s->phase==WAIT_RPM)){
        s->phase=DONE;s->reason=DISABLED;s->stable_tick=0;
    }
    if(ENABLE!=2||s->phase==WAIT||s->phase==WAIT_RPM||s->phase==DONE)return;
    if(s->phase==ARMED){
        if(now-s->start_tick>=START_WINDOW){s->phase=DONE;s->reason=TIMEOUT;return;}
        if(!good||s->rpm<=RPM_THRESHOLD){s->stable_tick=0;s->reason=STALE;return;}
        if(!s->stable_tick){s->stable_tick=now;return;}
        if(now-s->stable_tick<STABLE_TICKS)return;
        s->phase=PRESS;s->press_tick=now;s->tx_tick=now-SEND_INTERVAL;s->count=0;
    }
    if(s->phase==PRESS){
        if(now-s->press_tick>=HOLD_TICKS||s->count>=MAX_PRESS_FRAMES){
            s->phase=RELEASE;s->reason=SENT;s->releases=0;return;
        }
        if(now-s->tx_tick>=SEND_INTERVAL){emit(s,now,1);s->count++;}
    }
}
