/* R23 independent generic bottom text, 16px white in the matching SA0 R7 PAK.
 * V2 targets one slot with scalar UTF-8 text. Empty text clears that slot.
 * This flag is separate from icon expansion, and defaults OFF. Do not infer
 * HUD support from a successful BLE write. The user must opt in per device.
 */
static void bottom_status(hud_core *c,struct U5BottomStatus *out){
    memset(out,0,sizeof(*out));if(!c)return;
    out->enabled=!!c->bottom_enabled;out->sent_count=c->bottom_sent_count;
    if(!c->bottom_enabled||!c->active||!guidance_route(c)||c->text_rerouting)return;
    if((c->route.present&RGD_UPD_TIME_REMAINING)&&c->route.time_remaining<=14ULL*86400){
        /* R23b：按完整分钟显示，270 秒为 4min；不足一分钟保留 <1min。
         * 只调整显示取整，原始秒数、预计到达时刻和校时数据不变。 */
        unsigned seconds=(unsigned)c->route.time_remaining,minutes=seconds/60;
        if(seconds<60)snprintf(out->duration,sizeof(out->duration),"<1min");
        else if(minutes<60)snprintf(out->duration,sizeof(out->duration),"%umin",minutes);
        else if(minutes%60)snprintf(out->duration,sizeof(out->duration),"%uh%um",minutes/60,minutes%60);
        else snprintf(out->duration,sizeof(out->duration),"%uh",minutes/60);
        out->present|=1;
    }
    if((c->route.present&RGD_UPD_ETA)&&c->route.eta>=1577836800ULL&&c->route.eta<4102444800ULL){
        int64_t local=(int64_t)c->route.eta+(int64_t)c->text_zone*60;
        unsigned minutes=(unsigned)((local/60)%1440);
        snprintf(out->arrival,sizeof(out->arrival),"%02u:%02u",minutes/60,minutes%60);out->present|=2;
    }
    if((c->route.present&RGD_UPD_DISTANCE_REMAINING)&&c->route.distance_remaining<=0x00ffffffu){
        unsigned d=c->route.distance_remaining;
        if(d<1000)snprintf(out->distance,sizeof(out->distance),"%um",d);
        else{
            unsigned tenths=(d+50)/100;
            if(tenths%10)snprintf(out->distance,sizeof(out->distance),"%u.%ukm",tenths/10,tenths%10);
            else snprintf(out->distance,sizeof(out->distance),"%ukm",tenths/10);
        }
        out->present|=4;
    }
}
/* Reusable for future producers (e.g. sensor values). This encoder validates
 * text and length only; it does not invent temperature/voltage measurements. */
static size_t bottom_payload(uint8_t out[35],unsigned slot,const char *text){
    if(slot>=HC_BOTTOM_SLOTS||!text)return 0;
    size_t n=safe_utf8(text,out+3,HC_BOTTOM_TEXT_BYTES-1);
    if(text[n])return 0; /* Reject an oversized or malformed UTF-8 field. */
    for(size_t i=0;i<n;i++)if(out[3+i]<32||out[3+i]==127)return 0;
    out[0]=0xe2;out[1]=2;out[2]=(uint8_t)slot;out[3+n]=0;
    return n+4;
}
static void bottom_render(hud_core *c){
    if(!c->bottom_enabled&&!c->bottom_clear_pending)return;
    struct U5BottomStatus s;bottom_status(c,&s);
    for(unsigned i=0;i<HC_BOTTOM_SLOTS;i++){
        uint8_t payload[35];const char *v=c->display_on&&(s.present&(1u<<i))?s.text[i]:"";
        size_t n=bottom_payload(payload,i,v);if(n)enqueue(c,payload,n);
    }
}
