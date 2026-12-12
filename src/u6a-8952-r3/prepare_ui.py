"""Preserve U6A settings and add the Sinjet HUD relay controls."""
from pathlib import Path
import re

here=Path(__file__).resolve().parent
page=(here/"ui-base.html").read_text(encoding="utf-8")
old=(here/"ui-base-theme.js").read_text(encoding="utf-8")
assert page.count(old)==1
page=page.replace(old,(here/"theme.js").read_text(encoding="utf-8")+"\n"+(here/"hud.js").read_text(encoding="utf-8"))
page=page.replace("诊断 R1c</footer>","实时导航 R3</footer>")
page=page.replace("u6a-8952-r1c-log.txt","u6a-8952-r3-log.txt")
page=page.replace('aria-pressed="false">路引诊断</button>','aria-pressed="false">HUD 桥接</button>')
page=page.replace("记录识别、订阅和导航回包 · 开机默认开启","记录导航回包、HUD 转发和蓝牙断链 · 开机默认开启")
css="""
.u6-field {display:block;padding:14px 13px;color:var(--muted);font-size:12px}
.u6-field span {display:block;margin-bottom:8px}
.u6-select {display:block;width:100%;max-width:100%;min-height:44px;box-sizing:border-box;
  border:1px solid var(--line);border-radius:10px;background:var(--raised);color:var(--ink);padding:9px;font:inherit;font-size:13px}
.u6-line {border-top:1px solid var(--line);padding:14px 13px}
.u6-line .u6-hint {margin:0}
.u6-hud-head {display:flex;justify-content:space-between;align-items:center;gap:10px;padding:14px 13px}
.u6-diagnostics small {color:var(--muted);font-size:12px;line-height:1.5}
.u6-diagnostics input:disabled {opacity:.5}
.u6-card [data-error="true"] {color:#ffb9af}
.u6-setting-icon {width:20px;height:20px;flex:none;margin-right:12px;color:var(--accent,#84d6b8)}
.u6-setting-copy {display:flex;align-items:center;gap:0;min-width:0}
.u6-setting-copy > span {min-width:0}
.u6-compact {padding:15px 13px;display:flex;align-items:center;justify-content:space-between;gap:12px}
.u6-card .u6-line:first-child {border-top:0}
.u6-card + .u6-card {margin-top:14px}
.u6-detail > summary {cursor:pointer;padding:16px 13px;color:var(--ink);font-size:14px;font-weight:600;list-style-position:inside}
.u6-detail > summary:focus-visible {outline:2px solid var(--accent);outline-offset:-3px;border-radius:12px}
.u6-field .u6-setting-copy {display:flex}
.u6-note {font-size:12px;color:var(--muted);margin:8px 0 0;line-height:1.6}
.u6-live {font-size:12px;color:var(--muted);padding:0 13px 14px;overflow-wrap:anywhere}
.u6-trip-preview {display:flex;justify-content:space-between;gap:8px;font-variant-numeric:tabular-nums}
.u6-progress-track {height:5px;margin-top:10px;background:#1c2d28;border-radius:4px;overflow:hidden}
.u6-progress-track span {display:block;height:100%;width:0;background:#5386f6}
"""
page=page.replace("</style>",css+"</style>",1)
icons=(here/"test-icons.html").read_text(encoding="utf-8")
glyphs={
    'text':'<path d="M4 5h16M12 5v15M8 20h8"/>',
    'turn':'<path d="M5 20v-8a5 5 0 0 1 5-5h9M14 2l5 5-5 5"/>',
    'bottom':'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 14h18M9 14v6M15 14v6"/>',
    'progress':'<path d="M5 20V6a3 3 0 0 1 6 0v12a3 3 0 0 0 6 0V4M2 17l3 3 3-3M14 7l3-3 3 3"/>',
    'relay':'<path d="M8 6h8a4 4 0 0 1 0 8H8M11 3 8 6l3 3M13 11l3 3-3 3"/>',
    'book':'<path d="M12 5c-3-2-6-2-9-1v15c3-1 6-1 9 1 3-2 6-2 9-1V4c-3-1-6-1-9 1v15"/>',
    'eye':'<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
}
def icon(name):return '<svg class="u6-setting-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+glyphs[name]+'</svg>'
route='''<details class="u6-card u6-detail u6-nav-card">
  <summary>CarPlay 路引状态</summary>
  <div class="u6-line">
    <strong id="u6-phase">正在读取会话</strong>
    <p class="u6-hint" id="u6-transport">认证完成后自动订阅导航。</p>
    <div class="u6-counts">
      <div><strong id="u6-route">0</strong><span>路线更新</span></div>
      <div><strong id="u6-turn">0</strong><span>转向动作</span></div>
      <div><strong id="u6-lane">0</strong><span>车道引导</span></div>
    </div>
    <p class="u6-hint" id="u6-handshake">本次开机累计</p>
  </div>
</details>'''
panel='''<section data-u6-pane="nav" hidden>
  <h2>导航转发</h2>
  <div class="u6-card">
    <label class="u6-diagnostics"><span class="u6-setting-copy">'''+icon('relay')+'''<span><strong>自动转发导航</strong><small>连接已保存的 HUD，转发导航；关闭网页后继续运行</small></span></span>
      <input id="hud-relay" type="checkbox" role="switch" aria-label="自动转发导航" disabled></label>
    <div class="u6-line"><p class="u6-hint" id="hud-relay-result" role="status">正在读取转发状态</p></div>
  </div>
  <h2>HUD 连接</h2>
  <div class="u6-card">
    <div class="u6-hud-head"><strong id="hud-selected">选择设备后连接</strong><span id="hud-state" class="u6-chip">未连接</span></div>
    <div class="u6-actions"><button id="hud-scan" type="button" class="u6-button" disabled>搜索 HUD</button>
      <button id="hud-disconnect" type="button" class="u6-button u6-danger" disabled>断开 / 取消</button></div>
    <label class="u6-field" for="hud-device"><span>HUD 设备</span><select id="hud-device" class="u6-select" disabled><option value="">搜索后选择 HUD</option></select></label>
    <div class="u6-actions"><button id="hud-connect" type="button" class="u6-button" disabled>连接 HUD</button></div>
    <div class="u6-line"><p class="u6-hint" id="hud-result" role="status"></p></div>
    <div class="u6-line"><p class="u6-hint" id="hud-message" role="status"></p></div>
  </div>
  <h2>显示内容</h2>
  <div class="u6-card">
    <label class="u6-field" for="hud-text-mode"><span class="u6-setting-copy">'''+icon('text')+'''<span><strong>顶部文字</strong></span></span>
      <select id="hud-text-mode" class="u6-select" disabled>
        <option value="0">智能优先 · 动作 → 前方道路 → 当前道路</option>
        <option value="1">动作描述</option><option value="2">当前道路</option><option value="3">前方道路</option>
        <option value="4">剩余里程</option><option value="5">剩余时间 + 到达时刻</option>
      </select><p class="u6-note">缺少所选数据时自动使用智能文字。</p></label>
    <div class="u6-live" id="hud-text-live" role="status">等待导航文字</div>
    <label class="u6-diagnostics u6-line"><span class="u6-setting-copy">'''+icon('turn')+'''<span><strong>完整转向图标</strong><small>需 HUD 补齐图标资源，默认关闭</small></span></span>
      <input id="hud-icons" type="checkbox" role="switch" aria-label="完整转向图标" disabled></label>
    <label class="u6-diagnostics u6-line"><span class="u6-setting-copy">'''+icon('bottom')+'''<span><strong>底部文字栏</strong><small>时间 · 到达 · 里程；需 HUD 扩展文字通道，默认关闭</small></span></span>
      <input id="hud-bottom" type="checkbox" role="switch" aria-label="底部文字栏" disabled></label>
    <div class="u6-live u6-trip-preview" id="hud-bottom-live" hidden><span id="hud-bottom-duration">—</span><span id="hud-bottom-arrival">—</span><span id="hud-bottom-distance">—</span></div>
    <label class="u6-diagnostics u6-line"><span class="u6-setting-copy">'''+icon('progress')+'''<span><strong>路线进度</strong><small>已走灰色、剩余蓝色；需 HUD 扩展进度通道，默认关闭</small></span></span>
      <input id="hud-progress" type="checkbox" role="switch" aria-label="路线进度" disabled></label>
    <div class="u6-live" id="hud-progress-live" hidden><span id="hud-progress-label">等待路线距离</span><div class="u6-progress-track"><span id="hud-progress-fill"></span></div></div>
  </div>
  <h2>检查与测试</h2>
  <details class="u6-card u6-detail" id="hud-tests">
    <summary>显示测试</summary>
    <p class="u6-hint">停车时关闭自动转发并连接 HUD，测试约 3 秒后清屏。</p>
    <label class="u6-field" for="hud-test-kind"><span>测试项目</span><select id="hud-test-kind" class="u6-select" disabled>
      <option value="turn">左转 100 米</option><option value="lanes">六车道显示</option><option value="icons">新增转向图标</option>
      <option value="progress">路线进度</option><option value="bottom">底部三栏</option><option value="bottom_generic">底部通用文字示意</option></select></label>
    <label class="u6-field" id="hud-test-icon-field" for="hud-test-icon" hidden><span>转向图标</span>
      <select id="hud-test-icon" class="u6-select" disabled>'''+icons+'''</select></label>
    <p class="u6-hint" id="hud-test-preview">显示左转和 100 米距离。</p>
    <div class="u6-actions"><button id="hud-test" type="button" class="u6-button" disabled>发送显示测试</button></div>
    <div class="u6-line"><p class="u6-hint" id="hud-test-result" role="status"></p></div>
  </details>
  '''+route+'''
</section>
'''
start=page.index('<section data-u6-pane="nav"')
end=page.index('<section data-u6-pane="maintenance"',start)
page=page[:start]+panel+page[end:]
diagnostic='<label class="u6-diagnostics"><span><strong>诊断日志</strong><small>记录导航回包、HUD 转发和蓝牙断链 · 开机默认开启</small></span>'
assert page.count(diagnostic)==1
page=page.replace(diagnostic,'<label class="u6-diagnostics"><span class="u6-setting-copy">'+icon('book')+'<span><strong>诊断日志</strong><small>记录导航回包、HUD 转发和蓝牙断链 · 开机默认开启</small></span></span>')
page=page.replace('<summary>查看诊断快照</summary>','<summary>'+icon('eye')+'查看诊断快照</summary>')
assert not any(s in page for s in ('u6-mode-', 'u6-manual-', 'mode_immediate', 'mode_manual','send&session=','fw_sec','aliyun-oss-sdk.min.js'))
(here/"index.html").write_text(page,encoding="utf-8",newline="\n")
