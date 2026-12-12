/* R23 pure navigation additions. Included by hud_core.c after its lane mapper.
 * No radio, settings I/O or diagnostics dependency lives in this module.
 * Native SA0 status 0 draws blue; the native completed overlay stays gray.
 */
#define EXTRA_MAX_ROUTE_METERS 0x00ffffffu
static void extra_route_update(hud_core *c,const rgd_update_t *u){
    unsigned state=(u->present&RGD_UPD_ROUTE_STATE)?u->route_state:c->route.route_state;
    if(state==RGD_STATE_REROUTING){
        if(c->route.route_state!=state){
            c->progress_ready=0;c->progress_total=0;c->progress_clear_pending=c->progress_ever;
            c->notice_epoch++;
        }
        return;
    }
    if(state!=RGD_STATE_ROUTE_SET&&state!=RGD_STATE_PROCEED_TO_ROUTE)return;
    if(!(u->present&RGD_UPD_DISTANCE_REMAINING))return;
    uint32_t remaining=u->distance_remaining;
    if(!remaining||remaining>EXTRA_MAX_ROUTE_METERS){
        c->progress_ready=0;c->progress_clear_pending=c->progress_ever;return;
    }
    if(!c->progress_total||remaining>c->progress_total){
        c->progress_total=remaining;c->progress_rebases++;
    }
    c->progress_remaining=remaining;c->progress_ready=1;
}
static void extra_progress_render(hud_core *c){
    if(!c->progress_enabled||!c->progress_ready||!guidance_route(c)||!c->display_on){
        if(c->progress_wire_total||c->progress_clear_pending){
            const uint8_t clear[]={0x31};enqueue_major(c,0x34,clear,1);
            c->progress_wire_total=0;c->progress_clear_pending=0;
        }
        return;
    }
    uint32_t total=c->progress_total,remaining=c->progress_remaining;
    if(c->progress_wire_total==total&&c->progress_wire_remaining==remaining)return;
    if(c->progress_wire_total!=total){
        /* One unknown-traffic segment initializes a plain blue strip. This
         * does not assert the road is clear, and is not a map image upload. */
        const uint8_t strip[]={0x31,0,(uint8_t)total,(uint8_t)(total>>8),(uint8_t)(total>>16)};
        enqueue_major(c,0x34,strip,sizeof(strip));
    }
    const uint8_t distance[]={2,(uint8_t)remaining,(uint8_t)(remaining>>8),
        (uint8_t)(remaining>>16),(uint8_t)(remaining>>24),(uint8_t)total,
        (uint8_t)(total>>8),(uint8_t)(total>>16),(uint8_t)(total>>24)};
    enqueue(c,distance,sizeof(distance));
    c->progress_wire_total=total;c->progress_wire_remaining=remaining;
    c->progress_clear_pending=0;c->progress_ever=1;
}
static lane_slot *extra_notice_candidate(hud_core *c){
    if(!c->notice_enabled||!c->active||!c->display_on||!guidance_route(c)||
       !(c->route.present&RGD_UPD_LANE_INDEX)||!c->route.lane_guidance_showing)return NULL;
    lane_slot *s=lane(c,c->route.lane_guidance_index,0);
    if(!s||s->notice_epoch!=c->notice_epoch||s->notice_sent||!s->v.lane_complete||s->v.lane_count<7||s->v.lane_count>8)return NULL;
    /* A full snapshot also needs unique, contiguous lane numbers and usable
     * directions. Capacity-truncated or malformed groups never claim a total. */
    unsigned first=65535,seen=0,count=s->v.lane_count;
    for(unsigned i=0;i<count;i++)if(s->v.lanes[i].position<first)first=s->v.lanes[i].position;
    for(unsigned i=0;i<count;i++){
        const rgd_lane_t *l=&s->v.lanes[i];unsigned slot=l->position-first;uint8_t pair[2];
        if(slot>=count||(seen&(1u<<slot))||
           !hc_lane_pair(l->angles,l->angle_count,l->direction,l->status,pair))return NULL;
        seen|=1u<<slot;
    }
    return s;
}
static int extra_notice_frame(frame *out,unsigned lanes,unsigned group){
    if(lanes!=7&&lanes!=8)return 0;
    /* Stock messages format title:body. Keep both fields short enough for
     * one page: actual SA0 text is "前方:7条车道" / "前方:8条车道". */
    const char title[]="前方",body[]="7条车道";
    uint8_t payload[4+sizeof(title)-1+sizeof(body)-1]={0x34,16,sizeof(title)-1};
    memcpy(payload+3,title,sizeof(title)-1);
    payload[3+sizeof(title)-1]=sizeof(body)-1;
    memcpy(payload+4+sizeof(title)-1,body,sizeof(body)-1);
    payload[4+sizeof(title)-1]=(uint8_t)('0'+lanes);
    if(!pack_major(out,0x34,payload,sizeof(payload)))return 0;
    out->notice_group=(uint16_t)group;out->notice_count=(uint8_t)lanes;return 1;
}
