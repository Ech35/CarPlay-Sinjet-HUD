#include "core_adapter.h"
#include "core/hud_core.c"
int u5_core_set_text_mode(hud_core *c,unsigned mode){
    if(!c||mode>=HC_TEXT_MODE_COUNT)return -1;if(c->text_mode==mode)return 0;
    c->text_mode=mode;if(c->display_on)render(c,8);return 1;
}
void u5_core_set_text_zone(hud_core *c,int offset_minutes,int from_phone){
    if(!c||offset_minutes < -840||offset_minutes>840)return;
    int changed=c->text_zone!=offset_minutes;c->text_zone=offset_minutes;c->text_zone_phone=!!from_phone;
    if(changed&&(c->text_mode==HC_TEXT_TRIP_TIME||c->bottom_enabled)&&c->display_on)render(c,8);
}
int u5_core_set_bottom(hud_core *c,int enabled){
    if(!c||c->bottom_enabled==!!enabled)return 0;
    c->bottom_clear_pending=!enabled&&c->bottom_enabled&&c->phase==HC_READY?7:0;
    c->bottom_enabled=!!enabled;
    if(c->phase==HC_READY)bottom_render(c);
    return 1;
}
void u5_core_bottom_status(hud_core *c,struct U5BottomStatus *out){bottom_status(c,out);}
size_t u5_core_bottom_text_frame(uint8_t *out,size_t capacity,unsigned slot,const char *text){
    uint8_t payload[35];frame f;size_t n=bottom_payload(payload,slot,text);
    if(!n||!pack(&f,payload,n)||capacity<f.n)return 0;
    memcpy(out,f.bytes,f.n);return f.n;
}
void u5_core_text_status(hud_core *c,struct U5TextStatus *out){
    memset(out,0,sizeof(*out));if(!c){out->reason=HC_TEXT_WAITING;return;}
    out->mode=c->text_mode;out->sent_count=c->text_sent_count;
    out->offset_minutes=c->text_zone;out->offset_from_phone=c->text_zone_phone;
    out->available=top_text_format(c,out->line,&out->effective_mode,&out->reason)!=0;
    out->fallback=c->text_mode!=HC_TEXT_SMART&&out->reason!=HC_TEXT_OK&&out->reason!=HC_TEXT_WAITING;
}
void u5_core_set_extras(hud_core *c,int progress,int notice){
    if(!c)return;c->progress_enabled=!!progress;c->notice_enabled=!!notice;
    if(c->phase==HC_READY)extra_progress_render(c);
}
void u5_core_extra_status(hud_core *c,struct U5ExtraStatus *out){
    memset(out,0,sizeof(*out));if(!c)return;
    *out=(struct U5ExtraStatus){c->progress_enabled,c->notice_enabled,c->progress_ready,
        c->progress_total,c->progress_remaining,
        c->progress_ready&&c->progress_total?(uint32_t)((uint64_t)(c->progress_total-c->progress_remaining)*100/c->progress_total):0,
        c->progress_rebases,c->progress_sent_count,c->notice_sent_count,c->notice_last_lanes,c->notice_last_group};
}
size_t u5_core_encode_major(uint8_t *out,size_t capacity,unsigned major,const uint8_t *payload,size_t size){
    frame f;if(size>capacity||capacity-size<5||!pack_major(&f,major,payload,size))return 0;
    memcpy(out,f.bytes,f.n);return f.n;
}
size_t u5_core_notice_frame(uint8_t *out,size_t capacity,unsigned lanes){
    frame f;if(!extra_notice_frame(&f,lanes,0)||capacity<f.n)return 0;
    memcpy(out,f.bytes,f.n);return f.n;
}
hud_core *u5_core_create(uint16_t component){return hc_create(component);}
int u5_core_set_expanded_icons(hud_core *c,int enabled){
    if(!c||c->expanded_icons==!!enabled)return 0;
    c->expanded_icons=!!enabled;
    return 1;
}
size_t u5_core_encode_frame(uint8_t *out,size_t capacity,const uint8_t *payload,size_t size){
    frame f;
    if(capacity<5||size>capacity-5||!pack(&f,payload,size))return 0;
    memcpy(out,f.bytes,f.n);
    return f.n;
}
unsigned u5_core_session_end(hud_core *c){return hc_session_end(c);}
void u5_core_clear_display(hud_core *c){if(c&&c->phase==HC_READY)clear_nav(c);}
unsigned u5_core_input(hud_core *c,const uint8_t *p,size_t n,uint64_t now,uint64_t received_ms){
    return hc_input_received(c,p,n,now,received_ms);
}
void u5_core_selection(hud_core *c,struct U5Selection *out){
    *out=(struct U5Selection){65535,65535,255,255};if(!c)return;
    int index=current_index(c);if(index<0)return;
    out->raw_index=out->selected_index=(unsigned)index;
    man_slot *m=maneuver(c,index,0);
    if(m&&(m->v.present&RGD_MAN_TYPE))out->raw_type=out->selected_type=m->v.maneuver_type;
}
int u5_core_refresh(hud_core *c){
    if(!c||c->phase!=HC_READY||!c->active||!c->display_on||!guidance_route(c))return 0;
    render(c,3);return c->display_on;
}
int u5_core_has_guidance(hud_core *c){
    if(!c||!c->active||!guidance_route(c)||!(c->route.present&RGD_UPD_DIST_TO_MANEUVER))return 0;
    man_slot *m=maneuver(c,current_index(c),0);
    return m&&(m->v.present&RGD_MAN_TYPE);
}
int u5_core_resume(hud_core *c,uint64_t now,uint64_t max_age_ms){
    if(!c||!c->available)return 0;
    /* A lane or maneuver update cannot refresh an old distance. Keep the
     * route and maneuver cache so a new distance can still arrive as a delta. */
    if(!c->distance_received_ms||now<c->distance_received_ms||now-c->distance_received_ms>max_age_ms){
        c->route.present&=~RGD_UPD_DIST_TO_MANEUVER;
        return 0;
    }
    if(!u5_core_has_guidance(c))return 0;
    demand(c,now);
    return 1;
}
