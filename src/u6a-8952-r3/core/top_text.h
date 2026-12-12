/* R23 顶部文字：仅格式化已有结构化导航数据，不联网、不使用盒子墙上时间。
 * 输出上限沿用 120 UTF-8 字节。固定格式用字符均在当前 HUD 字体中可显示；
 * 最长 336 时的组合仍可放入 180px 文本框，不改变 HUD 布局或字号。 */
static const char *top_value(const char *s){return s+strspn(s," \t\r\n");}
static size_t top_copy(const char *prefix,const char *value,char out[121]){
    const char *v=top_value(value);size_t p=strlen(prefix);if(!*v||p>=120)return 0;
    size_t n=safe_utf8(v,(uint8_t *)out+p,120-p);if(!n)return 0;
    memcpy(out,prefix,p);out[p+n]=0;return p+n;
}
static size_t top_smart(hud_core *c,const rgd_maneuver_t *m,char out[121],unsigned *effective){
    size_t n=road_text(c,m,(uint8_t *)out,120,effective);out[n]=0;
    if(!n){*effective=HC_TEXT_MODE_COUNT;return 0;}
    return n;
}
static void top_text_clear_trip(hud_core *c){
    c->route.present&=~(RGD_UPD_ETA|RGD_UPD_TIME_REMAINING|RGD_UPD_DISTANCE_REMAINING);
    c->route.eta=c->route.time_remaining=0;c->route.distance_remaining=0;
}
static size_t top_text_format(hud_core *c,char out[121],unsigned *effective,unsigned *reason){
    memset(out,0,121);*effective=HC_TEXT_MODE_COUNT;*reason=HC_TEXT_OK;
    if(!c->active||!guidance_route(c)){*reason=HC_TEXT_WAITING;return 0;}
    man_slot *slot=maneuver(c,current_index(c),0);rgd_maneuver_t empty={0};
    const rgd_maneuver_t *m=slot?&slot->v:&empty;
    size_t n=0;
    switch(c->text_mode){
    case HC_TEXT_SMART:return top_smart(c,m,out,effective);
    case HC_TEXT_ACTION:n=top_copy("",m->description,out);*reason=HC_TEXT_NO_ACTION;break;
    case HC_TEXT_CURRENT_ROAD:n=top_copy("当前：",c->route.current_road,out);*reason=HC_TEXT_NO_CURRENT_ROAD;break;
    case HC_TEXT_NEXT_ROAD:n=top_copy("前方：",m->after_road_name,out);*reason=HC_TEXT_NO_NEXT_ROAD;break;
    case HC_TEXT_DISTANCE:
        *reason=HC_TEXT_NO_DISTANCE;
        if(!c->text_rerouting&&(c->route.present&RGD_UPD_DISTANCE_REMAINING)&&c->route.distance_remaining<=0x00ffffffu){
            unsigned d=c->route.distance_remaining;
            if(d<1000)n=(size_t)snprintf(out,121,"剩余%u米",d);
            else {unsigned tenths=(d+50)/100;n=(size_t)snprintf(out,121,"剩余%u.%u公里",tenths/10,tenths%10);}
        }
        break;
    case HC_TEXT_TRIP_TIME:
        *reason=HC_TEXT_NO_DURATION;
        if(c->text_rerouting||!(c->route.present&RGD_UPD_TIME_REMAINING)||c->route.time_remaining>14ULL*86400)break;
        *reason=HC_TEXT_NO_ETA;
        if(!(c->route.present&RGD_UPD_ETA)||c->route.eta<1577836800ULL||c->route.eta>=4102444800ULL)break;
        {
            char duration[48];uint64_t seconds=c->route.time_remaining;
            /* R23b：与底部栏统一，舍去不足一分钟的秒数，不提前进位。
             * ETA 仍直接使用导航原始时间戳，不能随剩余时长减一分钟。 */
            unsigned minutes=(unsigned)(seconds/60);
            /* R23: complete unit names for minutes / whole hours; a mixed
             * duration keeps the minute suffix compact so 3-digit hours fit. */
            if(seconds<60)snprintf(duration,sizeof(duration),"不足1分钟");
            else if(minutes<60)snprintf(duration,sizeof(duration),"%u分钟",minutes);
            else if(minutes%60)snprintf(duration,sizeof(duration),"%u小时%u分",minutes/60,minutes%60);
            else snprintf(duration,sizeof(duration),"%u小时",minutes/60);
            int64_t local=(int64_t)c->route.eta+(int64_t)c->text_zone*60;
            unsigned day_minutes=(unsigned)((local/60)%1440);
            /* 跨天仍只用 24 小时制 HH:MM，按用户要求不加“明日”。 */
            n=(size_t)snprintf(out,121,"%s · %02u:%02u到达",duration,day_minutes/60,day_minutes%60);
        }
        break;
    default:*reason=HC_TEXT_WAITING;break;
    }
    if(n&&n<=120){*effective=c->text_mode;*reason=HC_TEXT_OK;return n;}
    /* 固定模式所需数据缺失：智能内容临时补位；下次有效更新自动恢复。 */
    return top_smart(c,m,out,effective);
}
static void top_text_enqueue(hud_core *c){
    char text[121];unsigned effective,reason;size_t n=top_text_format(c,text,&effective,&reason);
    uint8_t payload[122]={5};if(n)memcpy(payload+1,text,n);
    enqueue(c,payload,n?n+1:2);
}
