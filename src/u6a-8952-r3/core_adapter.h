#ifndef U5_CORE_ADAPTER_H
#define U5_CORE_ADAPTER_H
#include "core/hud_core.h"
struct U5Selection {unsigned raw_index,selected_index,raw_type,selected_type;};
struct U5ExtraStatus {
    uint32_t progress_enabled,notice_enabled,progress_ready,progress_total,progress_remaining,
        progress_percent,progress_rebases,progress_sent_count,notice_sent_count,notice_last_lanes,notice_last_group;
};
API void u5_core_set_extras(hud_core *c,int progress,int notice);
API void u5_core_extra_status(hud_core *c,struct U5ExtraStatus *out);
API int u5_core_set_text_mode(hud_core *c,unsigned mode);
API void u5_core_set_text_zone(hud_core *c,int offset_minutes,int from_phone);
API void u5_core_text_status(hud_core *c,struct U5TextStatus *out);
API int u5_core_set_bottom(hud_core *c,int enabled);
API void u5_core_bottom_status(hud_core *c,struct U5BottomStatus *out);
/* V2 generic slot encoder: 0 left, 1 center, 2 right; empty text clears.
 * Rejects invalid UTF-8, ASCII controls and values over 31 UTF-8 bytes. */
API size_t u5_core_bottom_text_frame(uint8_t *out,size_t capacity,unsigned slot,const char *text);
API size_t u5_core_encode_major(uint8_t *out,size_t capacity,unsigned major,const uint8_t *payload,size_t size);
API size_t u5_core_notice_frame(uint8_t *out,size_t capacity,unsigned lanes);
API hud_core *u5_core_create(uint16_t component);
API int u5_core_set_expanded_icons(hud_core *c,int enabled);
API size_t u5_core_encode_frame(uint8_t *out,size_t capacity,const uint8_t *payload,size_t size);
API unsigned u5_core_input(hud_core *c,const uint8_t *p,size_t n,uint64_t now,uint64_t received_ms);
API unsigned u5_core_session_end(hud_core *c);
API void u5_core_clear_display(hud_core *c);
API int u5_core_refresh(hud_core *c);
API int u5_core_has_guidance(hud_core *c);
API int u5_core_resume(hud_core *c,uint64_t now,uint64_t max_age_ms);
API void u5_core_selection(hud_core *c,struct U5Selection *out);
#endif
