"""The chat panel: ChatGPT in an embedded browser, plus Push.

Sign in once; the login is kept in ~/Library/Application Support/ConsoleLite/web.
push(text) puts text into the chat's message box (send=True also presses Send).
The site is the store key "chat_url" (Settings > Chat; ChatGPT by default).
push() looks for the usual message box (a contenteditable div or a textarea),
so ChatGPT, Claude, Gemini and most other chat sites work.
"""

import json
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineScript
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

from store import DATA_DIR

DEFAULT_URL = "https://chatgpt.com/"
SKIN_CSS = Path(__file__).resolve().parent / "assets" / "chat_skin.css"

# Puts chat_skin.css on every page, marks the site on <html> (html.cl-chatgpt)
# so site-specific rules apply only there, and tags the message box
# (.cl-composer): the rounded box around the message field.
SKIN_JS = r"""
(function(css){
  function site(){
    var h = location.hostname, el = document.documentElement;
    if (!el) return;
    if (/(^|\.)chatgpt\.com$/.test(h)) el.classList.add('cl-chatgpt');
  }
  function style(){
    if (!document.documentElement || document.getElementById('cl-skin')) return;
    var s = document.createElement('style');
    s.id = 'cl-skin';
    s.textContent = css;
    (document.head || document.documentElement).appendChild(s);
  }
  function composer(){
    var ed = document.querySelector('.ProseMirror, #prompt-textarea, div[contenteditable="true"]');
    if (!ed || ed.closest('.cl-composer')) return;
    for (var n = ed.parentElement, i = 0; n && i < 12; n = n.parentElement, i++) {
      if (parseFloat(getComputedStyle(n).borderTopLeftRadius) >= 12) {
        n.classList.add('cl-composer');
        if (window.ResizeObserver) new ResizeObserver(fit).observe(n);
        return;
      }
    }
  }
  // The message box: 8 px from the panel's left, right and bottom edges,
  // the inset the Console's own pages use. ChatGPT pads it wider (and
  // unevenly: the thread's scroller keeps a strip free on the right for the
  // scroll bar), so pull its edges out, trim the padding under it, and stop
  // the scroll bar above it (.cl-scroller, --cl-dock-h in chat_skin.css).
  var INSET = 8;
  function fit(){
    var c = document.querySelector('.cl-composer');
    if (!c) return;
    var sc = c.parentElement;
    while (sc && !(sc.offsetWidth - sc.clientWidth > 4 &&
                   /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    if (!sc) return;
    sc.classList.add('cl-scroller');
    var pad = document.querySelector('.cl-dockpad');
    if (pad) pad.style.removeProperty('padding-bottom');
    c.style.removeProperty('margin-left');
    c.style.removeProperty('margin-right');
    var r = c.getBoundingClientRect(), s = sc.getBoundingClientRect();
    var L = r.left - s.left, R = s.right - r.right, B = s.bottom - r.bottom;
    // Only the narrow layout; a wide window centres the box in a column.
    if (L > INSET && L < 40) c.style.setProperty('margin-left', (INSET - L) + 'px', 'important');
    if (R > INSET && R < 50) c.style.setProperty('margin-right', (INSET - R) + 'px', 'important');
    if (B > INSET && B < 60) {
      for (var n = c.parentElement; n && n !== sc; n = n.parentElement) {
        var pb = parseFloat(getComputedStyle(n).paddingBottom);
        if (pb > 0) {
          n.classList.add('cl-dockpad');
          n.style.setProperty('padding-bottom', Math.max(0, pb - (B - INSET)) + 'px', 'important');
          break;
        }
      }
    }
    r = c.getBoundingClientRect();
    sc.style.setProperty('--cl-dock-h', Math.max(0, Math.round(s.bottom - r.top + INSET)) + 'px');
  }
  function all(){ site(); style(); composer(); fit(); }
  all();
  window.addEventListener('resize', fit);
  document.addEventListener('DOMContentLoaded', all);
  var t = null;
  new MutationObserver(function(){ if (!t) t = setTimeout(function(){ t = null; all(); }, 300); })
    .observe(document, {childList: true, subtree: true});
})(%s)
"""

# A normal desktop Chrome identity: some sign-in pages refuse "embedded" browsers.
USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")

PUSH_JS = r"""
(function(text, send){
  var el = document.querySelector('#prompt-textarea')
        || document.querySelector('div[contenteditable="true"]')
        || document.querySelector('textarea');
  if (!el) { return 'no-composer'; }
  var had = (el.tagName === 'TEXTAREA' ? el.value : (el.innerText || ''));
  if (had.trim().length && !/\s$/.test(had)) { text = '\n\n' + text; }  // a new piece = a new paragraph
  el.focus();
  if (el.tagName === 'TEXTAREA') {
    var set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
    set.call(el, el.value + text);
    el.dispatchEvent(new Event('input', {bubbles: true}));
  } else {
    var sel = window.getSelection();
    sel.selectAllChildren(el);
    sel.collapseToEnd();
    document.execCommand('insertText', false, text);
  }
  if (send) {
    setTimeout(function(){
      var b = document.querySelector('[data-testid="send-button"]')
           || document.querySelector('button[aria-label*="Send"]')
           || document.querySelector('button[aria-label*="send"]');
      if (b && !b.disabled) { b.click(); }
    }, 400);
  }
  return 'ok';
})(%s, %s)
"""


class ChatPanel(QWebEngineView):
    def __init__(self, store=None, parent=None):
        super().__init__(parent)
        self.store = store
        web = DATA_DIR / "web"
        web.mkdir(parents=True, exist_ok=True)
        # Parented to the APP, not this view: the page (child of this view) must
        # be gone before its profile, or Qt warns at quit.
        self.profile = QWebEngineProfile("consolelite", QApplication.instance())
        self.profile.setPersistentStoragePath(str(web))
        self.profile.setCachePath(str(web / "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.profile.setHttpUserAgent(USER_AGENT)
        self.add_skin()
        self.setPage(QWebEnginePage(self.profile, self))
        self.home()

    def add_skin(self):
        """The Console look for the chat page (assets/chat_skin.css)."""
        if not SKIN_CSS.is_file():
            return
        script = QWebEngineScript()
        script.setName("consolelite-skin")
        script.setSourceCode(SKIN_JS % json.dumps(SKIN_CSS.read_text(encoding="utf-8")))
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        script.setRunsOnSubFrames(False)
        self.profile.scripts().insert(script)

    def home(self):
        url = self.store.get("chat_url", DEFAULT_URL) if self.store is not None else DEFAULT_URL
        self.setUrl(QUrl(url))

    def push(self, text, send=False, done=None):
        """Put text into the chat's message box. done(result) gets 'ok' or 'no-composer'."""
        if not text:
            return
        js = PUSH_JS % (json.dumps(text), "true" if send else "false")
        self.page().runJavaScript(js, 0, done or (lambda _r: None))
