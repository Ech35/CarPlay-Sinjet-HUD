/* R3 settings are independent of CarPlay/BLE readiness. Atomic config writes
 * remain under the CGI lock; only the worker owns the converter and socket.
 * Legacy per-HUD icon settings are read until the user saves the new switch.
 * No clock producer, notification frame or i-stop command is added here. */
#define DISP_BOTTOM "/mnt/UDISK/u6hud-bottom.enabled"
#define DISP_PROGRESS "/mnt/UDISK/u6hud-progress.enabled"
#define DISP_TEXT "/mnt/UDISK/u6hud-text.mode"
#define DISP_ICONS "/mnt/UDISK/u6hud-icons.enabled"
static int display_read(const char *path,int fallback){
    int fd=open(path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return fallback;
    char b[2];int n=read(fd,b,sizeof(b));close(fd);
    return n==1&&b[0]>='0'&&b[0]<='5'?b[0]-'0':fallback;
}
static int display_bool(const char *path){return display_read(path,0)==1;}
static int display_save(const char *path,unsigned value){
    if(display_read(path,-1)==(int)value)return 0;
    char temp[96],v=(char)('0'+value);snprintf(temp,sizeof(temp),"%s.tmp",path);
    return ble_save_config(path,temp,&v,1);
}
